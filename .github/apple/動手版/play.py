"""真的用手玩動手版：python play.py 地名 尺寸 → 存照片、印出畫面上的字"""
import functools,http.server,sys,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding='utf-8')
import os
SITE=Path(os.environ["SITE_DIR"]);   # 環境變數 SITE_DIR＝別的資料夾；ONLINE=1 就去真的網址玩；NOGPU=1 顯示卡在忙別的事的時候用
OUT=Path(__file__).parent/"shots"; OUT.mkdir(exist_ok=True)
SIZES={"laptop":(1366,768,0),"her":(1600,764,0),"phone":(390,844,1),"phone-small":(360,640,1),"phone-wide":(740,360,1),"tablet":(820,1180,1)}
class Q(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,".wasm":"application/wasm",".js":"text/javascript",".webp":"image/webp"}
    def log_message(self,*a): pass
TEXTS=Path(Path(__file__).resolve().parent.parent/"字擋字.js").read_text(encoding="utf-8")
class Game:
    def __init__(s,pw,size,page="index_hands.html"):
        if os.environ.get("APPLE"): import 蘋果; s.size=size; s.w,s.h,s.touch=SIZES[size]; 蘋果.open_(s,pw,SITE,page); return   # 蘋果的瀏覽器走這條
        srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Q,directory=str(SITE))); threading.Thread(target=srv.serve_forever,daemon=True).start()
        s.size=size; s.w,s.h,s.touch=SIZES[size]; s.b=pw.chromium.launch(channel="chrome",args=["--autoplay-policy=no-user-gesture-required","--mute-audio",*(["--disable-gpu"] if os.environ.get("NOGPU") else [])]); s.c=s.b.new_context(viewport={"width":s.w,"height":s.h},has_touch=bool(s.touch),is_mobile=bool(s.touch)); s.p=s.c.new_page(); s.errs=[]; s.bad={}; s.n=0
        s.p.on("pageerror",lambda e:s.errs.append("頁面 "+str(e)[:300])); s.p.on("console",lambda m:s.errs.append(m.text[:200]) if m.type=="error" else None); s.p.on("requestfailed",lambda r:s.errs.append("沒拿到 "+r.url))
        s.url="https://realm-of-fading-beasts.github.io/?t="+str(id(s)) if os.environ.get("ONLINE") else f"http://localhost:{srv.server_address[1]}/{page}"; s._door(); s.fresh(); s.cdp=s.c.new_cdp_session(s.p) if s.touch else None; s.x=s.y=0
    def _door(s):   # 真的網址上沒有測試用的小門（mishouTest 只在自己電腦開），測試時自己打開；其他一個字都不改
        if not os.environ.get("ONLINE"): return
        def go(r):
            q=r.fetch(); b=q.text(); k="if (/^(localhost|127\\.)/.test(location.hostname)) window.mishouTest"; assert b.count(k)==1,b.count(k); r.fulfill(response=q,body=b.replace(k,"window.mishouTest"))
        s.p.route(lambda u:u.split("?")[0]=="https://realm-of-fading-beasts.github.io/",go)
    def wait(s,ms): s.p.wait_for_timeout(ms)
    def fresh(s):
        s.p.goto(s.url); s.p.evaluate("()=>{for(const i of ['p1','p2']){const e=document.getElementById(i);e.classList.remove('in');e.style.display='none'}document.getElementById('p3').classList.add('in')}"); s.wait(500)
    def go(s,z): s.z=z; s.click(f'.hot[data-zone="{z}"]'); s.wait(900); s.click('#place-door button'); s.wait(1400)
    def click(s,css,has=None):
        l=s.p.locator(css,has_text=has).first if has else s.p.locator(css).first; (l.tap if s.touch else l.click)(timeout=9000)
    def _t(s,kind): s.cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":[] if kind=="touchEnd" else [{"x":s.x,"y":s.y}]})
    def down(s,x,y):
        s.x,s.y=x,y
        if s.touch and s.cdp: s._t("touchStart")
        else: s.p.mouse.move(x,y); s.p.mouse.down()
    def move(s,x,y,ms=300,n=12):
        x0,y0=s.x,s.y
        for i in range(1,n+1):
            s.x,s.y=x0+(x-x0)*i/n,y0+(y-y0)*i/n
            s._t("touchMove") if s.touch and s.cdp else s.p.mouse.move(s.x,s.y); s.wait(ms/n)
    def up(s): s._t("touchEnd") if s.touch and s.cdp else s.p.mouse.up()
    def shot(s,name):
        s.n+=1; s.p.screenshot(path=str(OUT/f"{s.z}_{s.size}_{s.n:02d}_{name}.jpg"),type="jpeg",quality=82)
        for x in s.p.evaluate(TEXTS)["bad"]: s.bad.setdefault(x,name)
    def say(s): return s.p.evaluate("()=>[[...document.querySelectorAll('#place-say p')].map(p=>p.textContent).join('｜'),document.getElementById('place-ask').textContent,[...document.querySelectorAll('.there,#place-picks button,.mask')].filter(b=>getComputedStyle(b).visibility!=='hidden').map(b=>b.querySelector('span')?b.querySelector('span').textContent:b.firstChild.textContent).join('/')].join(' ‖ ')")
    def until(s,js,ms=15000): s.p.wait_for_function(js,timeout=ms)
    def end(s): print("玩的是",s.p.url[:60]); print("字檢查：",s.bad or "沒有擋到"); print("錯誤：",s.errs or "沒有"); s.b.close()
