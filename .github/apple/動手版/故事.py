"""伍航的故事從頭玩到尾。python 故事.py 尺寸 碎片 第一層 面具(舊|亮|兩|無) 第三層 第四層 車上 報紙|試魂卡 [停在哪一幕] [快]
每個動作都真的用手做（按住、拖、點），每一段拍照，字有沒有擋到自動查"""
import sys,time
from play import *
class Story(Game):
    ok=None
    def ev(s,js,a=None): return s.p.evaluate(js,a) if a is not None else s.p.evaluate(js)
    def chk(s,n,c,x=''):
        s.ok=s.ok or []; s.ok.append(bool(c)); print('✅' if c else '❌',n,x if not c or x else '',flush=True)
    def st(s): return s.ev("()=>{const a=mishouTest.at();return a&&a.state?a.state():null}")
    def tap(s,x,y): s.p.touchscreen.tap(x,y) if s.touch else s.p.mouse.click(x,y)
    def hurry(s):   # 字一句一句說：點一下換下一句
        s.tap(s.w*.5,s.h*.3)
    def has(s,t,ms=30000):
        end=time.time()+ms/1000
        while time.time()<end:
            if s.ev("t=>[...document.querySelectorAll('#place-picks.on button,.there.on')].some(b=>b.textContent.includes(t)&&getComputedStyle(b).visibility==='visible')",t): return True
            if s.fast: s.hurry()
            s.wait(260)
        s.shot('卡住'); raise SystemExit(f"❌ 等不到「{t}」　現在：{s.say()}　{s.st()}　{s.errs}")
    def btn(s,t,ms=30000):
        s.has(t,ms); s.wait(420); l=s.p.locator('#place-picks button,.there.on',has_text=t).first; (l.tap if s.touch else l.click)(timeout=9000); s.wait(500)
    fast=True
    def act(s,name,shot=True):   # 做一個動作
        s.until("()=>{const a=mishouTest.at();return a&&a.state&&a.state().way}",9000); end=time.time()+40
        while s.st().get('phase')==0 and time.time()<end: s.hurry(); s.wait(300)
        s.wait(350); q=s.st(); way=q['way']
        if shot: s.shot(name+'_前')
        if way in '按走站蹲寫閉眼':
            s.down(s.w*.5,s.h*.4); s.wait(1500); 
            if shot: s.shot(name+'_中')
            s.until("()=>mishouTest.at().state().phase===2",12000); s.up()
        elif way=='拉':
            dn=s.ev("()=>!!mishouTest.step().do.down"); y=s.h*(.25 if dn else .6); s.down(s.w*.5,y); s.move(s.w*.5,y+(1 if dn else -1)*min(260,s.h*.36),700); s.up()
        elif way=='遞':
            t,g=q['thing'],q['goal']; o=50 if s.touch else 0; s.down(t[0],t[1]+o); s.move(g['x'],g['y']+o,900,24); s.wait(500); 
            try: s.until("()=>mishouTest.at().state().phase===2",6000)
            finally: s.up()
        elif way=='敲':
            for i in range(s.ev("()=>mishouTest.step().do.n||5")): s.tap(s.w*.5,s.h*.36); s.wait(170)
        s.until("()=>mishouTest.at().state().phase===2",6000); s.wait(1500 if shot else 300); 
        if shot: s.hurry(); s.wait(900); s.shot(name+'_後')
        s.wait(200)
    def night(s,shard='湯',l1='拉開上衣',mask='舊',l3='不低頭',l4='把面具還給他',bus='答應他',take='試魂卡',shot=True):
        s.z='雨夜'; PART=os.environ.get('PART',''); s.ev("()=>{localStorage.removeItem('mishou-hero');const P=document.getElementById('p2');P.style.display='';goP2()}"); s.wait(3000); s.click('#city-btn'); s.wait(1200)
        if PART=='後': s.ev("o=>{Object.assign(mishouTest.hero,o);mishouTest.go('查驗')}",{'碎片':shard,'舊':0 if '還給' in l4 else 1,'亮':1 if mask in '亮兩' else 0,'鑰匙':1 if l3=='不低頭' else 0,'他有':1,'做過':{'第一層':'守','第三層':'守','第四層':'做'} if l3=='不低頭' else {'第一層':'走','第三層':'換','第四層':'換'}}); return s.late(bus,take,shot)
        if shot: s.shot('開頭')
        while not s.st().get('ready'): s.hurry(); s.wait(300)
        s.wait(2600); s.shot('碎片') if shot else None; a=dict((x[0],x[1:]) for x in s.st()['all'])[shard]; s.down(*a); s.wait(700); s.shot('抓住') if shot else None; s.until("()=>mishouTest.at().state().got",5000); s.up(); s.chk('抓到的碎片對',s.ev("()=>mishouTest.hero.碎片")==shard)
        s.wait(1500); s.shot('抓到了') if shot else None; s.btn('往前走'); s.has('跟上隊伍'); s.shot('上岸') if shot else None; s.btn('跟上隊伍'); s.has(l1); s.shot('第一層') if shot else None; s.btn(l1); s.act('第一層',shot); s.btn('往前走')
        while s.st()['phase']<1: s.hurry(); s.wait(300)
        s.wait(1300); s.shot('水窪') if shot else None
        for id in {'舊':['舊'],'亮':['亮'],'兩':['亮','舊'],'無':[]}[mask]:
            r=s.p.locator(f'.puddle[data-id="{id}"]').bounding_box(); x,y=r['x']+r['width']/2,r['y']+r['height']*.55; s.down(x,y); s.move(x,y-190,600); s.up(); s.wait(1500); s.shot('撿起'+id) if shot else None; s.until("()=>mishouTest.at().state().phase===1||mishouTest.at().state().phase===3",15000)
        if mask!='兩': s.btn('這樣就好' if mask!='無' else '都不撿')
        s.wait(500); s.shot('撿完') if shot else None; s.btn('往前走'); s.wait(2500); s.shot('黑車來') if shot else None; s.has(l3); s.wait(1200); s.shot('第三層') if shot else None; s.btn(l3); s.act('第三層',shot); s.btn('站起來' if l3=='不低頭' else '往前走')
        s.has(l4); s.shot('第四層') if shot else None; s.btn(l4); s.act('第四層',shot); s.btn('往前走')
        if PART=='前': print('   ',s.ev("()=>JSON.stringify(mishouTest.hero)")); return
        s.late(bus,take,shot)
    def late(s,bus,take,shot):
        s.wait(3000); s.shot('查驗') if shot else None; s.btn('伸出手',40000); s.wait(1500); s.shot('手環') if shot else None; s.btn('往前走')
        key=s.ev("()=>mishouTest.hero.鑰匙"); 
        if key: s.has('往前走'); s.wait(1200); s.shot('鑰匙') if shot else None; s.btn('往前走')
        s.until("()=>document.querySelectorAll('.offer.on').length===2"); s.wait(900); s.shot('大姊') if shot else None
        r=s.p.locator(f'.offer[data-id="{"報紙" if take=="報紙" else "書籤"}"] .offer-art *').first.bounding_box(); s.tap(r['x']+r['width']/2,r['y']+r['height']/2)
        if take=='報紙':
            for i,x in enumerate(['面具師','文字','燈籠']):
                s.until(f"""()=>document.querySelector('.news.ready .news-leaf:not(.turn) .news-item[data-id="{x}"]')"""); s.wait(900); r=s.p.locator(f'.news-leaf:not(.turn) .news-item[data-id="{x}"]').bounding_box(); s.tap(r['x']+r['width']/2,r['y']+r['height']/2); s.has('收起報紙' if i==2 else '翻到下一頁'); s.shot('報紙'+x) if shot else None; s.btn('收起報紙' if i==2 else '翻到下一頁')
        else: s.until("()=>document.querySelectorAll('.mark-pick.on').length===7"); s.wait(2300); r=s.p.locator('.mark-pick[data-id="霧桑"]').bounding_box(); s.tap(r['x']+r['width']/2,r['y']+r['height']/2); s.btn('收下這一張'); s.btn('拿在手上')
        s.has('上車'); s.shot('巴士') if shot else None; s.btn('上車'); s.wait(1500); s.shot('車上') if shot else None; s.has(bus,60000); s.wait(900); s.shot('伍航') if shot else None; s.btn(bus); s.act('車上選擇',shot); s.btn('睜開眼睛' if '裝睡' in bus or '閉上' in bus else '看向窗外'); go='翻開靡獸國日報' if take=='報紙' else '看看手上的試魂卡'; s.has(go,60000); s.shot('到霧桑') if shot else None
        print('   她是',s.ev("()=>[mishouTest.who(),mishouTest.hero.鑰匙,JSON.stringify(mishouTest.hero.做過)]")); s.btn(go)
    def end2(s):
        if os.environ.get("APPLE"): import 蘋果; 蘋果.errors(s)
        s.chk('字沒有互相擋到',not s.bad,s.bad); s.chk('沒有錯誤',not s.errs,s.errs); print(s.size,sum(s.ok),'/',len(s.ok)); s.b.close()
if __name__=='__main__':
    A=sys.argv[1:]
    with sync_playwright() as pw: g=Story(pw,A[0]); g.night(*A[1:8]); g.wait(1500); g.shot('下一幕'); g.end2()
