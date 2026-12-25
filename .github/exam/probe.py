"""問真的 Safari：雨夜為什麼沒有開始"""
import functools, http.server, json, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.stdout.reconfigure(encoding="utf-8")
from exam import *
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=s.serve_forever, daemon=True).start()
b = RealSafari(sys.argv[1], "laptop"); b.open(f"http://localhost:{s.server_address[1]}/"); time.sleep(6)
say = lambda n, js: print("問", n, "｜", b.run(js), flush=True)
state = "JSON.stringify({night: typeof window.mishouNight, trip: typeof window.mishouTrip, map: typeof window.mishouMap, test: typeof window.mishouTest, slip: typeof window.mishouSlip, err: window.ERR, p: [...document.querySelectorAll('.in')].map(e => e.id), size: [innerWidth, innerHeight]})"
say("版本", "navigator.userAgent"); say("一開始", state)
b.click("#hint1"); time.sleep(12); b.click("#enter1"); time.sleep(5); say("街道", state)
b.click("#city-btn"); time.sleep(6); say("按了以後", state); time.sleep(6); say("再等", state)
say("畫面", "document.getElementById('place') ? document.getElementById('place').className + ' ' + document.getElementById('place-say').textContent.slice(0, 60) : '沒有 place'")
b.close()
