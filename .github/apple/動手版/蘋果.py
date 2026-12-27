"""讓平常的測試也能在蘋果上跑：APPLE=safari（真的 Safari）| iphone | ipad（模擬器）| webkit（Safari 的核心，Windows 也能跑）
play.py 看到 APPLE 就會來這裡借一個「假的 page」，用法跟 Playwright 一樣，所以 故事.py、自動玩.py、自動尾.py 都不用改。"""
import base64, functools, http.server, io, json, os, subprocess, sys, threading, time
from pathlib import Path
KIND = os.environ.get("APPLE", "")
NOTE = """<script>window.ERR=[];addEventListener('error',e=>ERR.push('頁面 '+e.message+' 第'+e.lineno+'行 '+(e.error&&e.error.stack||'').slice(0,300)));addEventListener('unhandledrejection',e=>ERR.push('沒接住 '+String(e.reason&&e.reason.message||e.reason).slice(0,200)));{const c=console.error;console.error=(...a)=>{ERR.push('錯誤 '+a.join(' ').slice(0,200));c.apply(console,a)}}</script>"""

def serve(site, page):
    class Q(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".js": "text/javascript", ".webp": "image/webp"}
        def log_message(self, *a): pass
        def do_GET(self):   # 首頁最前面放一個小本子，把開頁時的錯記下來；其他一個字都不改
            if self.path.split("?")[0] != "/" + page: return super().do_GET()
            b = (Path(site) / page).read_text(encoding="utf-8").replace("<head>", "<head>" + NOTE, 1).encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(site))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://localhost:{srv.server_address[1]}/{page}"

FIND = """(css,has)=>{const v=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};return [...document.querySelectorAll(css)].filter(e=>!has||e.textContent.includes(has)).find(v)}"""

class Finger:
    """滑鼠或手指。真的 Safari 用 WebDriver 的手，一段一段送，按住的狀態會留著"""
    def __init__(s, page): s.p, s.x, s.y = page, 0, 0
    def _do(s, *steps):
        from selenium.webdriver.common.action_chains import ActionChains
        from selenium.webdriver.common.actions.pointer_input import PointerInput
        from selenium.webdriver.common.actions.action_builder import ActionBuilder
        m = PointerInput("touch" if s.p.touch else "mouse", "hand"); b = ActionBuilder(s.p.d, mouse=m, duration=0); b.devices = [m]
        for k, *a in steps:
            if k == "move": m.create_pointer_move(duration=a[2] if len(a) > 2 else 0, x=int(a[0]), y=int(a[1]), origin="viewport")
            elif k == "down": m.create_pointer_down(button=0)
            elif k == "up": m.create_pointer_up(button=0)
            elif k == "rest": m.create_pause(a[0])
        s.p.d.execute("actions", {"actions": [m.encode()]})
    def move(s, x, y): s.x, s.y = x, y; s._do(("move", x, y, 20))
    def down(s): s._do(("move", s.x, s.y, 0), ("down",))
    def up(s): s._do(("up",))
    def tap(s, x, y):
        s.x, s.y = x, y
        if s.p.touch: s.p.evaluate("()=>{window.TAP=[];if(!window.TAPON){window.TAPON=1;for(const k of ['touchstart','touchend','touchcancel','contextmenu','click'])addEventListener(k,e=>window.TAP.push(k),true)}}")
        s._do(("move", x, y, 0), ("down",), ("rest", .05), ("up",))
        if not s.p.touch: return
        time.sleep(.7); got = s.p.evaluate("window.TAP")   # 模擬器很慢，會把點一下當成長按：手指有碰到、但沒有變成「點」，才用程式補按，並且印出來
        if "click" not in got: print("   （手指碰到了但沒有變成點，補按）", got, s.p.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y),b=e&&(e.closest('button,a,[role=button]')||e);if(b)b.click();return b?b.tagName+'.'+b.className:'沒有東西'}", [x, y]), flush=True)
    click = tap

class Loc:
    def __init__(s, page, css, has=None): s.p, s.css, s.has = page, css, has
    @property
    def first(s): return s
    def bounding_box(s):
        for _ in range(60):
            r = s.p.evaluate("([c,h])=>{const e=(" + FIND + ")(c,h);if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left,y:r.top,width:r.width,height:r.height}}", [s.css, s.has])
            if r: return r
            time.sleep(.15)
        raise TimeoutError(f"找不到 {s.css} {s.has or ''}")
    def click(s, timeout=9000):
        a = None; end = time.time() + timeout / 1000   # 等它不動了再按
        while time.time() < end:
            r = s.bounding_box(); 
            if a and abs(a["x"] - r["x"]) < 1 and abs(a["y"] - r["y"]) < 1: break
            a = r; time.sleep(.12)
        x, y = r["x"] + r["width"] / 2, r["y"] + r["height"] / 2
        top = s.p.evaluate("([c,h,x,y])=>{const e=(" + FIND + ")(c,h),t=document.elementFromPoint(x,y);return !!t&&(e===t||e.contains(t)||t.contains(e))?'':(t?t.tagName+'#'+t.id+'.'+t.className:'畫面外')}", [s.css, s.has, x, y])
        if top: raise RuntimeError(f"按不到「{s.has or s.css}」，被 {top} 擋住")
        # 模擬器很慢，會把點一下當成長按，所以手機平板用程式按（上面已經確認手指按得到）
        if s.p.touch: s.p.evaluate("([c,h])=>{(" + FIND + ")(c,h).click()}", [s.css, s.has])
        else: s.p.mouse.tap(x, y)
    tap = click

class Page:
    """假的 Playwright page，後面是真的 Safari"""
    def __init__(s, driver, touch): s.d, s.touch, s.url = driver, touch, ""; s.mouse = s.touchscreen = Finger(s)
    def on(s, *a): pass
    def goto(s, url): s.url = url; s.d.get(url); time.sleep(1.5)
    def evaluate(s, js, arg=None): return s.d.execute_script("const f=(" + js.strip().rstrip(";") + ");return typeof f==='function'?f(arguments[0]):f", arg)
    def wait_for_timeout(s, ms): time.sleep(ms / 1000)
    def wait_for_function(s, js, timeout=15000):
        end = time.time() + timeout / 1000 * 2   # 考場比較慢，等兩倍
        while time.time() < end:
            if s.evaluate(js): return True
            time.sleep(.1)
        raise TimeoutError("等不到 " + js[:120])
    def locator(s, css, has_text=None): return Loc(s, css, has_text)
    def fill(s, css, text): s.evaluate("([c,t])=>{const e=document.querySelector(c);e.focus();e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}))}", [css, text])
    def screenshot(s, path, **k):
        from PIL import Image
        Image.open(io.BytesIO(s.d.get_screenshot_as_png())).convert("RGB").save(path, quality=82)

def wake(name):
    """先把模擬的 iPhone／iPad 開好（用最新的系統）"""
    sh = lambda *a: subprocess.run(["xcrun", "simctl", *a], capture_output=True, text=True, timeout=420).stdout
    all_ = json.loads(sh("list", "devices", "available", "-j"))["devices"]; ver = lambda k: [int(x) for x in k.split("iOS-")[-1].split("-")]
    want = {"iphone": "iPhone", "ipad": "iPad"}[name]; k = sorted((k for k in all_ if "iOS" in k and any(x["name"].startswith(want) for x in all_[k])), key=ver)[-1]
    d = [x for x in all_[k] if x["name"].startswith(want)][0]
    sh("boot", d["udid"]); sh("bootstatus", d["udid"], "-b"); sh("openurl", d["udid"], "https://example.com"); time.sleep(12); print("模擬器：", d["name"], k.split(".")[-1], flush=True); return d["udid"]

# 在她的電腦上測，一點聲音都不能出來：所有聲音先經過一個關到零的旋鈕
HUSH = """if(window.AudioNode){const c=AudioNode.prototype.connect;AudioNode.prototype.connect=function(d,...a){if(d instanceof AudioDestinationNode){const x=this.context;if(!x.HUSH){x.HUSH=x.createGain();x.HUSH.gain.value=0;c.call(x.HUSH,x.destination)}return c.call(this,x.HUSH,...a)}return c.call(this,d,...a)};const p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){this.muted=true;return p.call(this)}}"""

def open_(g, pw, site, page):
    """把 Game 接到蘋果的瀏覽器上"""
    g.url = serve(site, page); g.cdp = None; g.x = g.y = 0; g.errs = []; g.bad = {}; g.n = 0
    if KIND == "webkit":
        g.b = pw.webkit.launch(); g.c = g.b.new_context(viewport={"width": g.w, "height": g.h}, has_touch=bool(g.touch), is_mobile=bool(g.touch), device_scale_factor=2 if g.touch else 1); g.c.add_init_script(HUSH); g.p = g.c.new_page()
        g.p.on("pageerror", lambda e: g.errs.append("頁面 " + str(e)[:300])); g.p.on("console", lambda m: g.errs.append(m.text[:200]) if m.type == "error" else None); g.fresh(); return
    from selenium import webdriver
    o = webdriver.SafariOptions()
    if KIND != "safari":
        for k, v in {"platformName": "iOS", "safari:useSimulator": True, "safari:deviceType": {"iphone": "iPhone", "ipad": "iPad"}[KIND], "safari:deviceUDID": wake(KIND)}.items(): o.set_capability(k, v)
    for again in (3, 2, 1, 0):
        try: d = webdriver.Safari(options=o); break
        except Exception as e:
            print("   （Safari 還沒開好，再試）", str(e)[:120], flush=True)
            if not again: raise
            time.sleep(20)
    d.set_script_timeout(60); g.touch = int(KIND != "safari"); 
    if KIND == "safari": d.set_window_size(*map(int, os.environ.get("WIN", "1366x900").split("x")))
    class B:
        def close(s): d.quit()
    g.b = B(); g.p = Page(d, g.touch); g.size = KIND; g.fresh(); g.w, g.h = g.p.evaluate("[innerWidth,innerHeight]"); print("畫面", g.w, g.h, g.p.evaluate("navigator.userAgent")[-60:], flush=True)

def errors(g):
    if KIND and KIND != "webkit": g.errs += g.p.evaluate("window.ERR||[]")
