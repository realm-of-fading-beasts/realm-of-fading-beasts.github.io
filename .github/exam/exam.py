"""靡獸國官網的小考：像客人一樣從第一頁走到遊戲，檢查每種瀏覽器、每種螢幕是不是長得一樣。

用法：python exam.py 瀏覽器 [裝置…] [--url 網址] [--remember] [--speed 倍數]
瀏覽器：chrome msedge firefox webkit（蘋果 Safari 的核心） safari（真的 Safari） iphone ipad（模擬器裡的 Safari）
--speed：遊戲的時鐘走幾倍快（不寫＝8，1＝正常速度）。考的東西一樣；打鬥和闇島的警鈴永遠用正常速度
--part：1＝第一頁和雨夜，2＝雨夜第二次、報紙、圖卡，3＝六個地方，4＝霏煙、打鬥、闇島。可以連著寫，像 12。四段加起來跟從頭考到尾的題目一樣多
--remember：把這次的樣子記成標準答案（只在 Chrome 上做）
"""
import base64, functools, http.server, io, json, os, re, sys, threading, time as real
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent
OUT = SITE / "exam-result"
ANSWER = HERE / "answer"
DEVICES = {  # 名字: (寬, 高, 是不是用手指)
    "phone-small": (360, 640, True), "phone-bar": (390, 664, True), "phone": (390, 844, True), "phone-wide": (844, 390, True),
    "tablet": (820, 1180, True), "tablet-wide": (1180, 820, True),
    "laptop": (1366, 768, False), "desktop": (1920, 1080, False),
}
SPOT = 0.03      # 位置和大小，最多可以差螢幕的百分之三
PICTURE = 14     # 遊戲畫面，平均每一點最多差多少（0 到 255）

SPEED = 8        # 遊戲的時鐘走幾倍快
PART = "1234"    # 全部＝從頭考到尾。拆給好幾台同時考的時候，寫這台要考哪幾段（像 12、3、4），加起來題目一樣多
SAVED = HERE / "saved.json"   # 真的走過一次留下來的存檔：第一次走到地圖、雨夜走完


def slow(what):
    """哪個動作真的等超過 4 秒，就記一筆：考試變慢時才知道慢在哪"""
    def wrap(f):
        @functools.wraps(f)
        def go(*a, **k):
            t = real.time()
            try: return f(*a, **k)
            finally:
                if real.time() - t > 4: print(f"          慢 {real.time() - t:.0f} 秒 {what} {str(a[1] if len(a) > 1 else '')[:60]!r}", flush=True)
        return go
    return wrap


class Clock:
    """考卷裡說的「等幾秒」都是遊戲裡的秒數：遊戲快轉，考卷就跟著快轉"""
    b = None; speed = 1

    def set(self, k):
        if self.b: self.speed = k; self.b.run("k => __speed(k)", k)

    def time(self): return real.time() if not self.b else self.b.run("__V()")

    @slow("等")
    def sleep(self, s):
        if not self.b or self.speed == 1: return real.sleep(s)
        start, end = self.time(), real.time() + s + 3
        while self.time() - start < s and real.time() < end: real.sleep(.01)
        if s < .7: return
        drawn, end = self.b.run("__frames"), real.time() + 10   # 要拍照、量位置之前：真的畫過幾張、滑動都停了才算
        while real.time() < end and (self.b.run("__frames") < drawn + 3 or self.b.run("s => __sliding(s)", s)): real.sleep(.02)


time = Clock()

BOXES = """names => { const o = {}; for (const [k, q] of Object.entries(names)) { const onlyText = q.startsWith('字 '), s = onlyText ? q.slice(2) : q, e = document.querySelector(s); if (!e) { o[k] = null; continue; }
  const r = document.createRange(); r.selectNodeContents(e); const b = !onlyText && e.matches('button,img,#ts-data,.blbl') ? e.getBoundingClientRect() : r.getBoundingClientRect();
  o[k] = [b.left, b.top, b.width, b.height, getComputedStyle(e).fontSize]; } return { size: [innerWidth, innerHeight], boxes: o, scroll: document.documentElement.scrollWidth }; }"""
WATCH = """() => { window.GAP = 0; let l = performance.now(); (function f() { const n = performance.now(); GAP = Math.max(GAP, n - l); l = n; requestAnimationFrame(f); })(); if (!window.ERR) { window.ERR = []; addEventListener('error', e => ERR.push(String(e.message))); } }"""


class Playwright:
    def __init__(self, name, device):
        from playwright.sync_api import sync_playwright
        self.w, self.h, self.touch = DEVICES[device]
        self.pw = sync_playwright().start()
        kind = {"chrome": "chromium", "msedge": "chromium"}.get(name, name)
        # GitHub 的 Windows 沒有顯示卡：用 Windows 自己的軟體畫法（warp），比瀏覽器內建的快很多，大螢幕才考得完
        warp = ["--use-angle=d3d11-warp"] if sys.platform == "win32" and os.environ.get("GITHUB_ACTIONS") else []
        gpu = ["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", *warp]
        if warp: gpu += ["--disable-accelerated-2d-canvas", "--disable-gpu-rasterization"]   # 假顯示卡只畫打鬥，網頁的雨和霧用一般方法畫
        if warp and "4" not in PART: gpu = ["--disable-gpu"]   # 只有打鬥要立體畫面。假的顯示卡會把大螢幕的雨和霧塞爆，整個瀏覽器停十幾秒（12/28 量到）
        opts = {"channel": name, "args": gpu} if kind == "chromium" else {}
        if kind == "firefox": opts = {"firefox_user_prefs": {"webgl.force-enabled": True, "webgl.disabled": False, "webgl.angle.force-warp": sys.platform == "win32", "webgl.disable-fail-if-major-performance-caveat": True}}  # 考場沒有顯示卡，讓它用軟體畫
        self.browser = getattr(self.pw, kind).launch(**opts)
        ctx = {"viewport": {"width": self.w, "height": self.h}, "has_touch": self.touch}
        if kind != "firefox": ctx["is_mobile"] = self.touch
        self.page = self.browser.new_context(**ctx).new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
    def open(self, url): self.page.goto(url)
    @slow("問")
    def run(self, js, arg=None): return self.page.evaluate(js, arg)
    @slow("按")
    def click(self, css): (self.page.locator(css).tap if self.touch else self.page.locator(css).click)()
    @slow("點")
    def point(self, x, y): (self.page.touchscreen.tap if self.touch else self.page.mouse.click)(x, y)
    @slow("拍照")
    def shot(self):
        # 考場沒有顯示卡，大螢幕偶爾會拍到一半卡住：同一張最多拍三次。要檢查的東西一樣都沒少
        for again in (2, 1, 0):
            try: return Image.open(io.BytesIO(self.page.screenshot(timeout=60000))).convert("RGB")
            except Exception as e:
                if not again or "Timeout" not in str(e): raise
                print(f"    （拍照等太久，重拍，還剩 {again} 次）", flush=True)
    def close(self): self.browser.close(); self.pw.stop()


class RealSafari:
    """真的 Safari：電腦版，或模擬器裡的 iPhone、iPad。"""
    def __init__(self, name, device):
        from selenium import webdriver
        o = webdriver.SafariOptions()
        if name != "safari":
            o.set_capability("platformName", "iOS"); o.set_capability("safari:useSimulator", True)
            o.set_capability("safari:deviceType", {"iphone": "iPhone", "ipad": "iPad"}[name])
            o.set_capability("safari:deviceUDID", self.wake(name))
        for again in (2, 1, 0):
            try: self.d = webdriver.Safari(options=o); break
            except Exception:
                if not again: raise
                time.sleep(20)
        self.d.set_script_timeout(60)
        if name == "safari": self.d.set_window_size(1366, 900)
        self.errors = []; self.touch = name != "safari"
    @staticmethod
    def wake(name):
        """先把模擬的 iPhone／iPad 開好，再考試"""
        import subprocess
        sh = lambda *a: subprocess.run(["xcrun", "simctl", *a], capture_output=True, text=True, timeout=420).stdout
        all_ = json.loads(sh("list", "devices", "available", "-j"))["devices"]
        d = [x for k in sorted(all_) if "iOS" in k for x in all_[k] if x["name"].startswith({"iphone": "iPhone", "ipad": "iPad"}[name])][0]
        sh("shutdown", "all"); sh("boot", d["udid"]); sh("bootstatus", d["udid"], "-b"); sh("openurl", d["udid"], "https://example.com"); time.sleep(15); print("模擬器：", d["name"], flush=True)
        return d["udid"]
    def open(self, url): self.d.get(url)
    def run(self, js, arg=None): 
        # 開頭是「(…) =>」或「v =>」才是指令；句子中間有 => 的（像 find(b => …)）不是
        return self.d.execute_script(f"return ({js if re.match(r'(\([\w\s,]*\)|\w+)\s*=>', js) else '() => (' + js + ')'})(arguments[0])", arg)
    def click(self, css):
        # 模擬器很慢，會把「點一下」當成「長按選字」，所以手機平板用程式按
        if self.touch: self.d.execute_script("document.querySelector(arguments[0]).click()", css)
        else: self.d.find_element("css selector", css).click()
    def point(self, x, y):
        from selenium.webdriver.common.action_chains import ActionChains
        from selenium.webdriver.common.actions.pointer_input import PointerInput
        a = ActionChains(self.d); m = PointerInput("touch" if self.touch else "mouse", "p"); a.w3c_actions.devices = [m]
        m.create_pointer_move(x=int(x), y=int(y), origin="viewport"); m.create_pointer_down(button=0); m.create_pause(0.08); m.create_pointer_up(button=0); a.w3c_actions.perform()
    def shot(self): return Image.open(io.BytesIO(self.d.get_screenshot_as_png())).convert("RGB")
    def canvas(self):
        """考場的 Safari 拍不到畫面（全黑），所以直接從遊戲的畫布拿圖"""
        self.run("() => { const w = document.querySelector('#game-room iframe').contentWindow; window.SHOT = null; w.requestAnimationFrame(() => { window.SHOT = w.document.getElementById('canvas').toDataURL('image/jpeg', .9); }); }")
        for _ in range(100):
            data = self.run("window.SHOT")
            if data: return Image.open(io.BytesIO(base64.b64decode(data.split(",")[1]))).convert("RGB")
            time.sleep(0.2)
        raise TimeoutError("拿不到遊戲畫布")
    def close(self): self.d.quit()


ON_MAP = "document.getElementById('p3').classList.contains('in') && !document.querySelector('#place.open') && !mishouTrip().moving"


class Exam:
    def __init__(self, browser, device, url, remember):
        self.name, self.device, self.url, self.remember = browser, device, url, remember
        self.bad, self.seen, self.notes = [], {}, []
        self.b = (RealSafari if browser in ("safari", "iphone", "ipad") else Playwright)(browser, device)
        path = ANSWER / f"{device}.json"
        self.answer = json.loads(path.read_text(encoding="utf-8")) if path.exists() and not remember else {}

    def until(self, js, seconds, what):
        end, least = time.time() + seconds, real.time() + min(seconds, 20)   # 考場的電腦有快有慢：遊戲裡和真的時間都過了才算等太久
        while time.time() < end or real.time() < least:
            if self.b.run(js): return True
            real.sleep(0.15 if time.speed == 1 else 0.03)
        if self.b.run(js): return True   # 考場卡住很久才醒來的時候，時間到了也要再看最後一眼
        self.bad.append(f"等不到：{what}"); raise TimeoutError(what)

    def photo(self, tag, quality=80, names=None):
        """拍照的時候讓時鐘停住：考場沒有顯示卡，邊動邊拍會等不到。有 names 就在同一刻量位置"""
        k = time.speed
        if k != 1: time.set(0)
        try: self.b.shot().save(OUT / f"{self.name}_{self.device}_{tag}.jpg", quality=quality); return names and self.b.run(BOXES, names)
        finally:
            if k != 1: time.set(k)

    def look(self, page, names, apart=(), same=None):
        """東西都在螢幕裡、沒有疊在一起、位置跟標準答案一樣（same：只有這幾樣要跟答案比，其他會跟著故事動）"""
        self.until("!(document.getElementById('p3').getAnimations || (() => [])).call(document.getElementById('p3')).some(a => a.animationName === 'mapPeek' && a.playState === 'running')", 10, "地圖自己動一下的提示停下來")
        got = self.photo(page, 85, names); w, h = got["size"]; box = got["boxes"]; self.seen[page] = got
        if got["scroll"] > w + 1: self.bad.append(f"{page}：畫面比螢幕寬")
        for k, r in box.items():
            if r is None or r[2] < 1: self.bad.append(f"{page}：找不到 {k}"); continue
            if r[0] < -1 or r[1] < -1 or r[0] + r[2] > w + 1 or r[1] + r[3] > h + 1: self.bad.append(f"{page}：{k} 跑出螢幕 {[round(x) for x in r[:4]]}／{w}x{h}")
        for a, c in apart:
            p, q = box[a], box[c]
            if p and q and min(p[0] + p[2], q[0] + q[2]) - max(p[0], q[0]) > 2 and min(p[1] + p[3], q[1] + q[3]) - max(p[1], q[1]) > 2: self.bad.append(f"{page}：{a} 和 {c} 疊在一起")
        want = self.answer.get(page)
        if want and want["size"] == got["size"]:
            for k, r in box.items():
                e = want["boxes"].get(k)
                if not r or not e or (same is not None and k not in same): continue
                # 場景裡的話：各家瀏覽器換行會差一個字，所以不比寬度，只比位置和高度（高度＝有幾行）
                off = max(abs(r[0] - e[0]) / w, 0 if k == "話" else abs(r[2] - e[2]) / w, abs(r[1] - e[1]) / h, abs(r[3] - e[3]) / h)
                if off > SPOT: self.bad.append(f"{page}：{k} 跟標準答案差 {off:.1%}　{[round(x) for x in r[:4]]} 應該是 {[round(x) for x in e[:4]]}")

    def game_picture(self, tag):
        im = getattr(self.b, "canvas", self.b.shot)(); im.save(OUT / f"{self.name}_{self.device}_{tag}.jpg", quality=85)
        w, h = im.size; k = min(w / 16, h / 9); gw, gh = k * 16, k * 9; x, y = (w - gw) / 2, (h - gh) / 2
        return im.crop((int(x), int(y + gh * .14), int(x + gw), int(y + gh))).resize((48, 24), Image.BOX)

    @staticmethod
    def differ(a, b): return sum(abs(x - y) for p, q in zip(a.getdata(), b.getdata()) for x, y in zip(p, q)) / (48 * 24 * 3)

    def press_move(self, n):
        """點第 n 個招式（遊戲裡的座標換成螢幕座標）"""
        w, h = self.b.run("[innerWidth, innerHeight]"); k = min(w / 1920, h / 1080)
        self.b.point((w - 1920 * k) / 2 + (282 + (n - 1) * 458) * k, (h - 1080 * k) / 2 + 917 * k)

    def still(self, css, seconds=15):
        """大姊的話是一句一句浮出來的，會把前面的往上推。等它停下來再量"""
        old, same, end = None, 0, time.time() + seconds
        while same < 3 and time.time() < end:
            now = self.b.run(f"(() => {{ const e = document.querySelector('{css}'); return e ? Math.round(e.getBoundingClientRect().top) : null; }})()")
            same = same + 1 if now == old else 0; old = now; time.sleep(.7)

    def pick(self, text, seconds=30):
        """等畫面上出現這個選擇，再按下去"""
        find = f"[...document.querySelectorAll('#place-picks.on button')].find(b => b.textContent.includes('{text}'))"
        self.until(f"{find} !== undefined", seconds, f"選擇「{text}」"); time.sleep(.4); self.b.run(f"() => {{ {find}.click(); return 1; }}")

    def press(self, css, seconds=30):
        self.until(f"document.querySelector('{css}') !== null", seconds, css); time.sleep(.8); self.b.run(f"() => {{ document.querySelector('{css}').click(); return 1; }}")

    NOW = """() => { const on = e => getComputedStyle(e).visibility === 'visible', P = document.getElementById('place');
      return { open: P.classList.contains('open'), say: document.getElementById('place-say').textContent, more: !!document.querySelector('#place-more.on'),
        picks: [...document.querySelectorAll('#place-picks.on button, .there.on')].filter(on).map(b => b.textContent) }; }"""
    NOT = ("再走一次", "帶走你的試魂卡", "存成圖片", "守住")

    def walk(self, goal, what, like=(), stuck=60, seconds=420, never=()):
        """像玩家一樣往下走，走到 goal 為止：有字就點畫面看下一句，有選擇就選（like 裡的優先），要動手又不會動的就按「繼續」。
        同一個畫面停太久就是卡住了，不會一直等"""
        b = self.b; last = None; since = idle = time.time(); began = moved = real.time()
        while real.time() - began < seconds:
            if b.run(goal): return
            t = b.run(self.NOW); key = (t["say"], tuple(t["picks"]))
            if key != last and real.time() - moved > 8: print(f"          慢 {real.time() - moved:.0f} 秒，這一句才換：{(last or ('',))[0][:24]}　畫了 {b.run('window.__frames')} 張", flush=True)
            if key != last: last = key; since = idle = time.time(); moved = real.time()
            if time.time() - since > stuck and real.time() - moved > 20: break   # 遊戲裡停了 60 秒，真的也停了 20 秒，才算卡住
            can = [x for x in t["picks"] if any(k in x for k in like) or not any(n in x for n in (*self.NOT, *never))]
            if t["more"]: w, h = b.run("[innerWidth, innerHeight]"); b.point(w * .5, h * .3); idle = time.time()
            elif can:
                x = next((x for k in like for x in can if k in x), can[0]); time.sleep(.4)
                b.run("t => { const e = [...document.querySelectorAll('#place-picks.on button, .there.on')].find(b => b.textContent === t); if (e) e.click(); return 1; }", x); idle = time.time()
            elif t["open"] and time.time() - idle > 2.5: b.run("() => { document.getElementById('place-ease').click(); return 1; }"); idle = time.time()
            time.sleep(.5)
        self.bad.append(f"走不到：{what}，停在「{(last or ('',))[0][:40]}」{list((last or ('', ()))[1])}"); raise TimeoutError(what)

    def night(self):
        """飄雨的那夜：從下船走到大姊面前，先挑試魂卡、拿在手上（一站一站走），回到雨夜重選，再讀報紙（有鑰匙，自由走）"""
        b = self.b; hands = {"報紙": '字 .offer[data-id="報紙"] > small', "書籤": '字 .offer[data-id="書籤"] > small', "話": "#place-say p", "回街上": "#place-back"}
        b.click("#city-btn"); self.walk("document.querySelectorAll('.offer.on').length === 2", "大姊遞來報紙和試魂卡"); self.still("#place-say p")
        self.look("3b-offer", hands, [("報紙", "書籤"), ("報紙", "話"), ("書籤", "話"), ("報紙", "回街上")])
        self.press('.offer[data-id="書籤"]'); self.until("document.querySelectorAll('.mark-pick.on').length === 7", 20, "七張書籤"); time.sleep(2.2)
        self.look("3c-marks", {"問": "#place-ask", **{n: f'.mark-pick[data-id="{n}"] img' for n in ("古奔", "汎托")}}, [("古奔", "汎托")], same=("問",))
        self.press('.mark-pick[data-id="霧桑"]'); self.pick("收下這一張"); self.pick("拿在手上")
        self.walk(ON_MAP, "搭巴士走到地圖"); time.sleep(1.5); t = b.run("mishouTrip()")
        if t["mode"] != "route" or t["now"] != "霧桑" or len(set(t["order"])) != 8: self.bad.append(f"挑霧桑的書籤、拿在手上，應該從霧桑開始一站一站走：{t}")
        self.look("4a-trip", {"標題": "#map-title .mt1", "第幾站": "#trip-stop", "回雨夜": "#trip-again", "這一站": '.hot[data-zone="霧桑"]'}, [("標題", "第幾站"), ("第幾站", "回雨夜")])
        b.run("""() => { document.querySelector('.hot[data-zone="古奔"]').click(); return 1; }"""); time.sleep(.8)
        if b.run("document.getElementById('textscape').classList.contains('open')"): self.bad.append("還沒到的站，不應該打得開")

    def night2(self):
        """回到雨夜重選：再走到大姊面前，這次讀報紙"""
        b = self.b
        b.run("() => { document.getElementById('trip-again').click(); return 1; }"); self.walk("document.querySelectorAll('.offer.on').length === 0 && mishouTest.at() !== null && document.querySelector('.shard') !== null", "重新走一次這一夜", ("重新走一次",))
        self.walk("document.querySelectorAll('.offer.on').length === 2", "第二次走到大姊面前")
        b.run("() => { mishouTest.hero.鑰匙 = 1; return 1; }")   # 有拿到鑰匙的人（要幫人撿面具才有，這裡直接給），才能自由走。重走會全部忘記，所以現在才給
        self.press('.offer.on[data-id="報紙"]', 40)
        for n, article in enumerate(("小角落", "文字", "日期")):
            self.until(f"""document.querySelector('.news.ready .news-leaf:not(.turn) .news-item[data-id="{article}"]') !== null""", 30, f"報紙第 {n + 1} 頁"); time.sleep(1.2)
            self.photo(f"3d-news{n + 1}")
            self.press(f'.news-leaf:not(.turn) .news-item[data-id="{article}"]'); self.pick("收起報紙" if n == 2 else "翻到下一頁")
        self.walk(ON_MAP, "讀完報紙走到地圖"); time.sleep(1.5)
        if b.run("mishouTrip()")["mode"] != "free": self.bad.append("有鑰匙，應該可以自由走")
        b.run("() => { mishouTest.hero.完 = 1; return 1; }")   # 後面要一個一個地方檢查：當成故事已經走完的人，中間才不會被下一幕接走

    def cards(self):
        """圖卡：地圖上不放入口（小麻糬說放在那裡太怪），走完一個地方才拿得到。大張的圖要真的打得開、存得下來"""
        b = self.b; big = "(() => { const i = document.querySelector('#cards-one img'); return i.complete && i.naturalWidth === 1080 && i.getAttribute('src').includes('g01'); })()"
        if b.run("document.getElementById('card-door') !== null || document.getElementById('map-title').textContent.includes('圖卡')"): self.bad.append("地圖上不應該有圖卡的連結")
        b.run("() => { window.mishouCard('g01'); return 1; }"); self.until(big, 30, "大張的圖卡"); time.sleep(.8)
        self.look("4c-card", {"圖": "#cards-one img", "存": '#cards-do [data-do="save"]', "關上": '#cards-do [data-do="back"]'}, [("圖", "存"), ("圖", "關上"), ("存", "關上")])
        b.run("fetch('cards/g01.jpg').then(r => r.blob()).then(x => { window.CARD = x.type + x.size; }) && 1"); self.until("/^image.jpeg[0-9]{5,}/.test(window.CARD || '')", 30, "要存的圖")
        self.press('#cards-do [data-do="back"]'); self.until("!document.getElementById('cards').classList.contains('open')", 20, "關上圖卡"); time.sleep(1)

    def visit(self, zone, name):
        """走進一個地方：字和能碰的東西都在螢幕裡、往下走一步有反應、回得來。沒動手的話，過一陣子會出現「繼續」"""
        b = self.b; words = "document.getElementById('place-say').textContent"; way = ".there.on, #place-picks.on button, .owlbell, .mask, .spot, #place-ease.on"
        b.click("#place-door button"); self.until(words + ".length > 4", 25, f"{zone}的第一段話")
        self.until("document.querySelector('#place-pic.in') !== null && document.getElementById('place-pic').naturalWidth > 0", 30, f"{zone}的圖")
        self.walk(f"document.querySelector('{way}') !== null && !document.querySelector('#place-more.on')", f"{zone}可以往下走", stuck=45, never=("回地圖",)); time.sleep(1.4)
        self.look(f"6-{name}", {"回地圖": "#place-back", "話": "#place-say p", "往下走": f":is({way})"}, [("回地圖", "話"), ("話", "往下走"), ("回地圖", "往下走")], same=("回地圖",))
        if zone != "霏煙":   # 霏煙的森林只有一句話，說完就是回地圖
            old = b.run(f"() => {{ const now = {words}, again = [...document.querySelectorAll('#place-picks.on button')].find(x => x.textContent === '再走一次'); (again || document.querySelector('{way}')).click(); return now; }}")   # 看字和按下去要在同一刻。走太快、已經到最後一句的，就按「再走一次」
            fresh = f"({words}.length > 4 && {words} !== {json.dumps(old)})"
            self.walk(fresh, f"{zone}往下走以後的話", like=("再走一次",), stuck=60, never=("回地圖",))   # 按了要有反應；要點畫面就點，要用手玩的就按「繼續」
        time.sleep(1)
        self.photo(f"7-{name}")
        b.click("#place-back"); time.sleep(1.4)
        if b.run("document.querySelector('#place.open') !== null"): self.bad.append(f"{zone}：按回地圖沒有回去")

    def far(self, css):
        """闇島：按下去馬上警鈴大作、變黑、忘記，回到第一頁（小麻糬 12/28）"""
        b = self.b; k = time.speed; time.set(1); b.click(css); self.until("document.getElementById('border-warning').classList.contains('show')", 3, "按闇島，警鈴馬上響"); time.set(k)
        if b.run("document.getElementById('textscape').classList.contains('open') || document.querySelector('#place.open') !== null"): self.bad.append("闇島：不應該打開介紹卡或走進去")
        self.until("document.getElementById('border-warning').classList.contains('forgot')", 20, "闇島：變黑、忘記"); self.photo("12-andao")
        # 那句話要留著等玩家點（12/29 Claude Duet 回報：字太快不見、跟下一段疊在一起）。沒點以前不准自己走
        self.until("getComputedStyle(document.getElementById('bw-more')).opacity > .5", 20, "闇島：出現「點一下畫面，繼續」"); time.sleep(5)
        if b.run("!document.getElementById('border-warning').classList.contains('show')"): self.bad.append("闇島：忘記那句話還沒點就自己不見了")
        b.click("#border-warning")
        self.until("!document.getElementById('border-warning').classList.contains('show') && !document.getElementById('p3').classList.contains('in')", 40, "闇島：忘記以後離開地圖")

    def fight(self):
        """走進遊戲，出一招，再回地圖"""
        b = self.b
        time.set(1)   # 打鬥照正常速度
        b.click('#feiyan-door [data-way="開打"]'); self.until("window.mishouSeconds", 150, "遊戲開打"); time.sleep(2)
        self.notes.append(f"按下到開打 {b.run('mishouSeconds'):.1f} 秒")
        # 考場沒有顯示卡，邊玩邊拍一張要等 20～40 秒。先讓遊戲停一下再拍，拍到的是同一個畫面
        nap = lambda v: (b.run("v => { document.querySelector('#game-room iframe').contentWindow.mishouSleep(v); return 1; }", v), time.sleep(.5 if v else 0))
        nap(True); now = self.game_picture("8-fight"); nap(False)
        if self.remember: now.save(ANSWER / f"{self.device}.png")
        elif (ANSWER / f"{self.device}.png").exists():
            d = self.differ(now, Image.open(ANSWER / f"{self.device}.png").convert("RGB")); self.notes.append(f"遊戲畫面差 {d:.1f}")
            if d > PICTURE: self.bad.append(f"遊戲畫面跟標準答案不一樣（差 {d:.1f}）")
        self.press_move(1); time.sleep(4); nap(True)
        d = self.differ(now, self.game_picture("9-after-move")); self.notes.append(f"出招後變了 {d:.1f}")
        if d < 2: self.bad.append("點了招式，畫面沒有反應")
        self.look("10-in-game", {"回地圖": "#game-back"})
        nap(False)
        b.click("#game-back"); time.set(SPEED if time.b else 1); time.sleep(1.5)
        if b.run("document.querySelector('#game-room.open') !== null"): self.bad.append("按回地圖沒有回去")

    def keep(self, name):
        """留存檔給分段考用：SAVE_NIGHT=1 從頭考一次就會更新"""
        if not os.environ.get("SAVE_NIGHT"): return
        old = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {}
        old[name] = self.b.run("() => ({ ...localStorage })"); SAVED.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")

    def resume(self, name, mode):
        """分段考的第 2、3、4 段：拿前一段走完那一刻的存檔，直接從地圖開始"""
        b = self.b; saved = json.loads(SAVED.read_text(encoding="utf-8"))[name]
        if mode == "free": saved["mishou-hero"] = json.dumps({**json.loads(saved["mishou-hero"]), "完": 1}, ensure_ascii=False)   # 跟從頭考的一樣：雨夜走完，就當成故事已經走完的人
        b.open(self.url); b.run("o => { for (const k in o) localStorage.setItem(k, o[k]); return 1; }", saved)
        b.open(self.url); b.run(WATCH)
        if b.run("typeof __speed === 'function'"): time.b = b; time.set(SPEED)
        b.run("() => { for (const i of ['p1', 'p2']) { const e = document.getElementById(i); e.classList.remove('in'); e.style.display = 'none'; } document.getElementById('p3').classList.add('in'); return 1; }")
        self.until(ON_MAP, 30, "從存檔回到地圖"); time.sleep(1.5)
        if b.run("mishouTrip()")["mode"] != mode: self.bad.append("從存檔回到地圖，走法不對")

    def take(self):
        b = self.b; t = real.time()
        def took(what): nonlocal t; print(f"        {self.device} {what}：{real.time() - t:.0f} 秒", flush=True); t = real.time()
        if "1" in PART: self.first(); took("第一頁、雨夜第一次"); self.keep("走到地圖")
        elif "2" in PART: self.resume("走到地圖", "route"); took("從存檔開始")
        else: self.resume("雨夜走完", "free"); took("從存檔開始")
        if "2" in PART: self.again(); took("雨夜第二次、報紙、圖卡")
        if "3" in PART: self.places(("中泱", "遺窠", "衛霓", "汎托", "古奔", "霧桑")); took("六個地方")
        if "4" in PART: self.places(("霏煙",)); took("霏煙"); self.last(); took("打鬥、闇島")
        else: self.doors(); took("每扇門按得到")
        self.bad += [f"程式錯誤：{e[:160]}" for e in (b.errors + (b.run("ERR") or []))[:5]]

    zones = {z: f'.hot[data-zone="{z}"]' for z in ("中泱", "遺窠", "霏煙", "衛霓", "汎托", "古奔", "霧桑", "闇島")}

    def first(self):
        b = self.b; b.open(self.url); b.run(WATCH)
        if b.run("typeof __speed === 'function'"): time.b = b; time.set(SPEED)
        time.sleep(1.5)
        self.until("document.getElementById('beast-svg').naturalWidth > 0", 30, "第一頁的狼"); self.look("1-start", {"提示": "#hint1"})
        b.click("#hint1"); self.until("document.getElementById('enter1').classList.contains('show')", 60, "踏入靡獸國的按鈕"); time.sleep(1.5)
        self.look("2-legend", {"第一段": "#para0", "第二段": "#para1", "第三段": "#para2", "踏入": "#enter1", "踏入的字": "字 #enter1"}, [("第三段", "踏入的字"), ("第一段", "第二段"), ("第二段", "第三段")])
        b.click("#enter1"); time.sleep(4.5)
        self.look("3-city", {"按鈕": "#city-btn"})
        self.night()

    def again(self):
        b = self.b; zones = self.zones; self.night2()
        self.look("4-map", {"標題": "#map-title .mt1", **zones})
        if time.speed == 1: self.notes.append(f"官網最久停 {b.run('Math.round(GAP)')} 毫秒")   # 快轉的時候量不準，不寫
        self.keep("雨夜走完")
        self.cards()

    def places(self, only):
        b = self.b; zones = self.zones
        card = {"地名": "#ts-name", "地形": "#ts-terrain", "引文": "#ts-quote", "比例": "#ts-data", "關閉": "#ts-close"}
        PLACES = {"中泱": "zhongyang", "遺窠": "yike", "衛霓": "weini", "汎托": "fantuo", "古奔": "guben", "霧桑": "wusang", "霏煙": "feiyan"}
        for z in PLACES:
            if z not in only: continue   # 闇島一按就警鈴，放到最後考
            b.click(zones[z]); time.sleep(3 if z in ("中泱", "霏煙") else 2)
            apart = [("地名", "標題"), ("標題", "關閉"), ("地形", "引文"), ("引文", "比例"), ("地名", "關閉")]; more = {"標題": "#map-title .mt1"}
            if z == "霏煙": more |= {"走進去": "#place-door button", "守住": '#feiyan-door [data-way="開打"]', "從頭": '#feiyan-door [data-way="從頭"]'}; apart += [("守住", "比例"), ("從頭", "關閉"), ("守住", "標題"), ("守住", "引文"), ("守住", "從頭"), ("守住", "地名"), ("守住", "地形"), ("從頭", "地形")] + [("走進去", k) for k in ("守住", "從頭", "地名", "地形", "引文", "比例", "標題", "關閉")]   # 12/27 起，霏煙也走得進去
            else:
                more |= {"走進去": "#place-door button"}; apart += [("走進去", k) for k in ("地名", "地形", "引文", "比例", "標題", "關閉")]
                if b.run("document.querySelector('#feiyan-door.show') !== null"): self.bad.append("別的地方也出現遊戲按鈕")
            self.look(f"5-card-{PLACES[z]}", card | more, apart)
            self.visit(z, PLACES[z])
            if z != "霏煙": b.click("#ts-close"); time.sleep(1.2)

    def doors(self):
        """分段考才有：這一段走完以後，每個地方的按鈕都要按得到（前一段留下的東西，不可以擋住後面的）"""
        b = self.b
        for z in ("中泱", "遺窠", "衛霓", "汎托", "古奔", "霧桑", "霏煙"):
            b.click(self.zones[z]); time.sleep(2.6)
            fight = ('#feiyan-door [data-way="開打"]', '#feiyan-door [data-way="從頭"]') if z == "霏煙" else ()
            if fight and b.run("document.documentElement.classList.contains('on-story')"):   # 故事還在走：這兩顆本來就要收起來
                if b.run("document.querySelector('#feiyan-door').getClientRects().length > 0"): self.bad.append("霏煙：故事還沒走完，打鬥的按鈕不應該出現")
                fight = ()
            for q in ("#place-door button", *fight):
                hit = b.run("q => { const e = document.querySelector(q); if (!e) return '找不到'; const r = e.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return t && (t === e || e.contains(t)) ? '' : t ? (t.id || t.className || t.tagName) + ' ' + t.textContent.slice(0, 20) : '跑出螢幕'; }", q)
                if hit: self.bad.append(f"{z}：{q} 被擋住，按不到：{hit}")
            b.click("#ts-close"); time.sleep(1.2)

    def last(self):
        b = self.b; zones = self.zones
        try: self.fight()
        except Exception as e:
            # 雲端的真 Safari、假 iPhone、假 iPad 沒有顯示卡，連空白的遊戲都打不開（12/26 用 probe.py 對照過）。照樣算沒過，但後面的繼續考
            if not isinstance(b, RealSafari): raise
            self.bad.append(f"打鬥沒有考到（這台考場打不開立體畫面）：{type(e).__name__} {str(e)[:120]}")
            b.run("() => { document.querySelector('#game-back').click(); return 1; }"); time.set(SPEED if time.b else 1); time.sleep(1.5)
        b.click("#ts-close"); time.sleep(1.2)
        self.look("11-back", {"標題": "#map-title .mt1", **zones})
        self.far(zones["闇島"])

    def go(self):
        try: self.take()
        except Exception as e: self.bad.append(f"考到一半停了：{type(e).__name__} {re.sub(chr(10) + ' *', ' ', str(e))[:900]}"); self.bad += [f"程式錯誤：{x[:200]}" for x in self.b.errors[:5]]
        try: self.photo("last", 85)
        except Exception: pass
        time.b = None; time.speed = 1
        try: self.b.close()
        except Exception: pass
        (OUT / f"{self.name}_{self.device}{'' if PART == '1234' else '_' + PART}.json").write_text(json.dumps(self.seen, ensure_ascii=False, indent=1), encoding="utf-8")
        if self.remember: (ANSWER / f"{self.device}.json").write_text(json.dumps(self.seen, ensure_ascii=False, indent=1), encoding="utf-8")
        print(("✅" if not self.bad else "❌"), self.name, self.device, "｜", "，".join(self.notes), flush=True)
        for x in self.bad: print("    -", x, flush=True)
        (OUT / f"{self.name}_{self.device}{'' if PART == '1234' else '_' + PART}_成績.txt").write_text("\n".join(["過" if not self.bad else "沒過", *self.notes, *self.bad]), encoding="utf-8")
        return not self.bad


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128   # 原本只讓 5 個人排隊，圖一次來太多就「連不到」

    def handle_error(self, *a): pass   # 瀏覽器自己先掛斷的，不用印


class Quiet(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"   # 同一條線可以一直用，不用每張圖都重新連
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".js": "text/javascript", ".webp": "image/webp"}
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"): return super().do_GET()
        # 真的 Safari 不會告訴我們開頁時的錯，所以在最前面放一個小本子記下來
        catch = "<script>window.ERR=[];addEventListener('error',e=>ERR.push(e.message+' 第'+e.lineno+'行 '+(e.error&&e.error.stack||'').slice(0,300)))</script>"
        if SPEED != 1: catch += "<script>" + (HERE / "clock.js").read_text(encoding="utf-8") + "</script>"
        page = (SITE / "index.html").read_text(encoding="utf-8").replace("<head>", "<head>" + catch, 1).encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(page))); self.end_headers(); self.wfile.write(page)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]; remember = "--remember" in args; url = args[args.index("--url") + 1] if "--url" in args else None
    if "--speed" in args: i = args.index("--speed"); SPEED = int(args[i + 1]); del args[i:i + 2]
    if "--part" in args: i = args.index("--part"); PART = args[i + 1]; del args[i:i + 2]
    plain = [a for a in args if not a.startswith("--") and a != url]
    OUT.mkdir(exist_ok=True); ANSWER.mkdir(exist_ok=True)
    if not url:
        s = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
        threading.Thread(target=s.serve_forever, daemon=True).start(); url = f"http://localhost:{s.server_address[1]}/"
    devices = plain[1:] or (["laptop"] if plain[0] in ("safari", "iphone", "ipad") else list(DEVICES))
    ok = []
    for d in devices: t = real.time(); ok.append(Exam(plain[0], d, url, remember).go()); print(f"    {d}：{(real.time() - t) / 60:.1f} 分鐘", flush=True)
    print(f"{sum(ok)} / {len(ok)} 通過"); sys.exit(0 if all(ok) else 1)
