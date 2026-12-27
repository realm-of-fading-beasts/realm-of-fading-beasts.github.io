"""在真的 Safari 上，像客人一樣從第一頁按到雨夜，每一步都問它現在怎麼了"""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "動手版")); import 蘋果; from play import *
Q = "()=>JSON.stringify({night:typeof mishouNight,test:typeof mishouTest,map:typeof mishouMap,open:document.getElementById('place')&&document.getElementById('place').className,say:document.getElementById('place-say')&&document.getElementById('place-say').textContent.slice(0,50),pages:[...document.querySelectorAll('.in')].map(e=>e.id),hidden:document.hidden,focus:document.hasFocus(),err:window.ERR})"
FPS = "()=>{window.F=0;const t=performance.now();(function f(){F++;if(performance.now()-t<2000)requestAnimationFrame(f)})();return 1}"
g = Game(None, "laptop"); ev = g.p.evaluate; g.z = "先問"
def say(n): print("問", n, "｜", ev(Q), flush=True)
def step(n, f):
    try: f(); time.sleep(3); say(n); g.shot(n)
    except Exception as e: print("❌", n, type(e).__name__, str(e)[:300], flush=True); say(n); g.shot(n + "_壞")
print("版本", ev("navigator.userAgent")); g.p.goto(g.url); time.sleep(4); say("第一頁"); g.shot("第一頁"); ev(FPS); time.sleep(3); print("一秒畫幾張", ev("F/2"))
step("引言", lambda: (g.click("#hint1"), g.until("()=>document.getElementById('enter1').classList.contains('show')", 40000)))
step("街道", lambda: g.click("#enter1")); time.sleep(3)
step("雨夜", lambda: g.click("#city-btn")); ev(FPS); time.sleep(3); print("一秒畫幾張", ev("F/2")); time.sleep(6); say("再等"); g.shot("再等"); g.b.close()
