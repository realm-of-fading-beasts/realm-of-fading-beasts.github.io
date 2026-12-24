"""找原因用的小測試：遊戲在某個瀏覽器打不開時，看是從哪一種畫面開始壞。

用法：python probe.py 瀏覽器（safari iphone ipad chrome webkit…） [只測哪幾種…]
同一個瀏覽器依序打開：單純的一個色塊 → 空白遊戲 → 舊版遊戲 → 新版遊戲，記下畫布有沒有斷線、斷線前在做什麼。
"""
import functools, http.server, json, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from exam import Playwright, Quiet, RealSafari, SITE

OLD = "11bdfcf"   # 比較用的舊版遊戲
SPY = """<script>
window.P = { log: [], frames: 0, texMB: 0, bufMB: 0, compile: 0, lost: null, alerts: [] };
{ const t0 = performance.now(), at = () => Math.round(performance.now() - t0), say = s => P.log.push(at() + ' ' + s);
  window.alert = s => { P.alerts.push(String(s)); say('跳出訊息 ' + s); };
  addEventListener('error', e => say('錯誤 ' + e.message)); addEventListener('unhandledrejection', e => say('錯誤 ' + (e.reason && e.reason.message || e.reason)));
  const get = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (k, a) { const gl = get.call(this, k, a); if (gl && /webgl/.test(k) && !gl.SEEN) { gl.SEEN = 1; window.GL = gl;
      this.addEventListener('webglcontextlost', e => { P.lost = { at: at(), why: e.statusMessage || '', frames: P.frames, last: P.tail() }; say('畫布斷線'); }, true);
      const i = gl.getExtension('WEBGL_debug_renderer_info'); say(k + ' ' + JSON.stringify(a) + ' ' + (i && gl.getParameter(i.UNMASKED_RENDERER_WEBGL)) + ' 最大圖 ' + gl.getParameter(gl.MAX_TEXTURE_SIZE)); } return gl; };
  // 只記名字和次數，記太細會把遊戲拖垮
  const G = WebGL2RenderingContext.prototype, ring = new Array(40).fill(''); let k = 0, busy = 0; P.tail = () => [...ring.slice(k % 40), ...ring.slice(0, k % 40)].join(' ');
  for (const n of Object.getOwnPropertyNames(G)) { const d = Object.getOwnPropertyDescriptor(G, n); if (typeof d.value !== 'function' || n === 'getError' || n === 'isContextLost') continue; const f = d.value, slow = /compile|link|getProgramParameter|getShaderParameter|readPixels|finish/.test(n);
    G[n] = function (...a) { ring[k++ % 40] = n; busy = 1;
      if ((n === 'texImage2D' && a.length > 8) || n === 'texStorage2D') P.texMB += a[3] * a[4] * 4 / 1048576; else if (n === 'renderbufferStorage') P.texMB += a[2] * a[3] * 4 / 1048576; else if (n === 'bufferData') P.bufMB += (typeof a[1] === 'number' ? a[1] : a[4] || (a[1] && a[1].byteLength) || 0) / 1048576;
      if (!slow) return f.apply(this, a); const b = performance.now(), r = f.apply(this, a), took = performance.now() - b; P.compile += took; if (took > 300) say(n + ' 花了 ' + Math.round(took) + ' 毫秒'); return r; }; }
  const raf = requestAnimationFrame.bind(window); (function f() { if (busy) { P.frames++; if (P.frames === 1 || P.frames === 30) say('畫了第 ' + P.frames + ' 張'); busy = 0; } raf(f); })();
}
</script>"""
PLAIN = """<!DOCTYPE html><meta charset="utf-8"><style>html,body,canvas{margin:0;width:100%;height:100%}</style>SPY<canvas id="canvas"></canvas><script>
const c = document.getElementById('canvas'); c.width = innerWidth * devicePixelRatio; c.height = innerHeight * devicePixelRatio; const g = c.getContext('webgl2', {});
const p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, '#version 300 es\\nvoid main(){gl_Position=vec4(vec2(gl_VertexID%2,gl_VertexID/2)*1.6-0.8,0.,1.);}'], [g.FRAGMENT_SHADER, '#version 300 es\\nprecision mediump float;uniform float t;out vec4 o;void main(){o=vec4(.6+.2*sin(t),.4,.3,1.);}']]) { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); g.attachShader(p, h); }
g.linkProgram(p); g.useProgram(p); const u = g.getUniformLocation(p, 't'); (function f(n) { g.viewport(0, 0, c.width, c.height); g.uniform1f(u, n / 500); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); requestAnimationFrame(f); })(0);
</script>"""
PASTE = PLAIN.replace("getContext('webgl2', {})", "getContext('webgl2', { alpha: false, depth: true, antialias: false, preserveDrawingBuffer: true })").replace("(function f(n) {", """
const fb = g.createFramebuffer(), tx = g.createTexture(); g.bindTexture(g.TEXTURE_2D, tx); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, c.width, c.height, 0, g.RGBA, g.UNSIGNED_BYTE, null); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.NEAREST);
g.bindFramebuffer(g.FRAMEBUFFER, fb); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, tx, 0); (function f(n) { g.bindFramebuffer(g.FRAMEBUFFER, fb);""").replace("requestAnimationFrame(f); })(0)", "g.bindFramebuffer(g.READ_FRAMEBUFFER, fb); g.bindFramebuffer(g.DRAW_FRAMEBUFFER, null); g.blitFramebuffer(0, 0, c.width, c.height, 0, 0, c.width, c.height, g.COLOR_BUFFER_BIT, g.NEAREST); requestAnimationFrame(f); })(0)")
LOOK = """() => { const c = document.getElementById('canvas'); window.SHOT = null; requestAnimationFrame(() => { const s = document.createElement('canvas'); s.width = 32; s.height = 18; const x = s.getContext('2d'); try { x.drawImage(c, 0, 0, 32, 18); const d = x.getImageData(0, 0, 32, 18).data; let t = 0, m = 0; for (let i = 0; i < d.length; i += 4) { const v = (d[i] + d[i+1] + d[i+2]) / 3; t += v; m = Math.max(m, v); } SHOT = [Math.round(t / (d.length / 4)), Math.round(m)]; } catch (e) { SHOT = String(e); } }); return 1; }"""


def build(root):
    """把要比較的幾種版本排在暫存資料夾裡"""
    game = SITE / "game"; page = (game / "index.html").read_text(encoding="utf-8")
    def put(name, html, pck=None):
        d = root / name; d.mkdir(); (d / "index.html").write_text(html.replace("<head>", "<head>" + SPY, 1), encoding="utf-8")
        for f in game.iterdir():
            if f.name not in ("index.html", "index.pck"): shutil.copy(f, d / f.name)
        if pck: (d / "index.pck").write_bytes(pck)
    nohack = re.sub(r"\{\s*const gl = WebGL2RenderingContext\.prototype, original.*?\n\}\n", "", page, count=1, flags=re.S); assert nohack != page
    new = (game / "index.pck").read_bytes(); empty = (Path(__file__).parent / "empty.pck").read_bytes()
    git = lambda f: subprocess.run(["git", "-c", "safe.directory=*", "show", f"{OLD}:game/{f}"], cwd=SITE, capture_output=True).stdout
    (root / "色塊").mkdir(); (root / "色塊" / "index.html").write_text(PLAIN.replace("SPY", SPY), encoding="utf-8")
    put("空白遊戲", nohack, empty); put("空白遊戲_跳過立體", page, empty)
    if git("index.pck"): put("舊版", git("index.html").decode("utf-8"), git("index.pck"))
    put("新版", page, new); put("新版_不跳過立體", nohack, new)
    put("新版_畫質一倍", page.replace("<head>", "<head><script>Object.defineProperty(window,'devicePixelRatio',{get:()=>1});</script>", 1), new)
    shutil.copytree(root / "色塊", root / "色塊_再一次")
    (root / "色塊_用貼的").mkdir(); (root / "色塊_用貼的" / "index.html").write_text(PASTE.replace("SPY", SPY), encoding="utf-8")
    # 把引擎的某一步換掉，看是不是它害畫布斷線
    script = (game / "index.js").read_text(encoding="utf-8"); blit = "if(gl.blitFramebuffer&&!context.defaultFboForbidBlitFramebuffer){"; assert blit in script
    def swap(name, html, pck, js): put(name, html, pck); (root / name / "index.js").write_text(js, encoding="utf-8")
    swap("空白遊戲_不用貼的", nohack, empty, script.replace(blit, "if(false){")); swap("新版_不用貼的", page, new, script.replace(blit, "if(false){"))
    fence = "<head><script>{const G=WebGL2RenderingContext.prototype;G.fenceSync=()=>({});G.deleteSync=()=>{};G.isSync=()=>true;G.clientWaitSync=()=>0x911A;G.getSyncParameter=()=>0x9119;}</script>"
    put("空白遊戲_不等顯示卡", nohack.replace("<head>", fence, 1), empty)
    put("空白遊戲_畫質一倍", nohack.replace("<head>", "<head><script>Object.defineProperty(window,'devicePixelRatio',{get:()=>1});</script>", 1), empty)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); name, only = sys.argv[1], sys.argv[2:]
    root = Path(tempfile.mkdtemp()); build(root)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root))); threading.Thread(target=s.serve_forever, daemon=True).start()
    start = lambda: (RealSafari if name in ("safari", "iphone", "ipad") else Playwright)(name, "laptop" if name in ("safari", "iphone", "ipad") else "phone")
    b = start()
    for v in only or ["色塊", "空白遊戲", "空白遊戲_跳過立體", "舊版", "新版", "新版_不跳過立體", "新版_畫質一倍", "色塊_再一次"]:
        if not (root / v).exists(): continue
        try:
            b.open(f"http://localhost:{s.server_address[1]}/{v}/"); end = time.time() + 45
            while time.time() < end:
                time.sleep(.5); p = b.run("window.P ? { lost: P.lost, frames: P.frames } : null")
                if p and (p["lost"] or p["frames"] > 150): break
            b.run(LOOK); time.sleep(1); p = b.run("P"); size = b.run("[canvas.width, canvas.height, devicePixelRatio, innerWidth, innerHeight]"); shot = b.run("window.SHOT")
            print(f"{'❌ 斷線' if p['lost'] else '✅ 正常' if p['frames'] > 30 else '⚠️ 沒畫'}　{name}　{v}｜畫了 {p['frames']} 張，畫布 {size}，亮度 {shot}，圖 {p['texMB']:.0f}MB，資料 {p['bufMB']:.0f}MB，編譯 {p['compile']:.0f} 毫秒", flush=True)
            for x in p["log"][:14]: print("      ", x[:260], flush=True)
            if p["lost"]: print("       斷線前：", json.dumps(p["lost"], ensure_ascii=False)[:1800], flush=True)
        except Exception as e:
            print(f"❌ {name}　{v}｜{type(e).__name__} {str(e)[:200]}", flush=True)
            # 斷線太多次，瀏覽器會整個停掉：重新打開再測下一種
            try: b.close()
            except Exception: pass
            b = start()
    b.close(); shutil.rmtree(root, ignore_errors=True)
