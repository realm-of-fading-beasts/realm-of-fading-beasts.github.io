"""自己一直玩下去的小機器人。python 自動玩.py 尺寸 從哪一幕 種子 最多幾步 [hero 的設定 JSON] [trip 的設定 JSON]
每走到一步就拍照、記下來；按鈕用種子亂選。卡住 25 秒就算死路"""
import sys,time,json,random
from 故事 import *
LOG=[]
def run(g,start,seed,most,hero={},trip={},shot=True,secs=100,stop=()):
    R=random.Random(seed); ev=g.ev; g.z='自動'+start+str(seed); g.ok=g.ok or []; t0=time.time(); last=None; stuck=time.time(); n=0; path=[]
    if start=='地圖': pass
    elif start: ev("([o,t,s])=>{Object.assign(mishouTest.hero,o);if(Object.keys(t).length)Object.assign(mishouTest.trip,t);mishouTest.open(s)}",[hero,trip,start])
    g.wait(900); name=lambda: ev("()=>{const P=document.getElementById('place');if(!P.classList.contains('open'))return document.querySelector('#game-room.open')?'打鬥':document.querySelector('#cards.open')?'卡片':document.getElementById('border-warning').classList.contains('show')?'警鈴':document.getElementById('p3').classList.contains('in')?'地圖':'其他';const s=mishouTest.step(),d=Object.values(mishouTest.places).find(p=>Object.values(p.steps).includes(s));return P.dataset.at+'/'+(d?Object.keys(d.steps).find(k=>d.steps[k]===s):'?')}")
    while time.time()-t0<secs and n<most:
        at=name()
        if at!=last:
            path.append(at); last=at; stuck=time.time(); n+=1; g.wait(700); 
            if at in stop or at.split('/')[0] in stop: break
            if shot and '/' in at: g.wait(900); g.shot(at.replace('/','_'))
        if time.time()-stuck>25: g.shot('卡住'); print('❌ 卡住在',at,g.say(),g.st()); g.ok.append(False); break
        if at in('其他','警鈴'): g.wait(500); continue
        if at=='卡片': ev("()=>document.querySelector('#cards.open button')&&document.querySelector('#cards.open button').click()"); g.wait(600); continue
        if at in('地圖','打鬥'): break
        a=ev("()=>{const a=mishouTest.at(),s=mishouTest.step();return a?{act:s.act,st:a.state?a.state():null,skip:!!a.skip,done:!!a.done}:null}")
        if a and a['act']=='動手' and a['st']['phase']<2:
            try: g.act(at.split('/')[1],shot)
            except Exception as e: g.shot('動作卡住'); print('❌ 動作卡住',at,g.st(),str(e)[:120]); g.ok.append(False); break
            stuck=time.time(); continue
        if a and a['act']=='岔路' and not a['st']['busy']: s=a['st']; side=-s['owl'] if R.random()<.75 else s['owl']; g.btn('走左邊' if side<0 else '走右邊'); g.wait(1900); stuck=time.time(); continue
        if a and a['act']=='寫名字': g.wait(900); g.p.fill('.name-box input','小晃測試'); g.shot('寫好名字'); g.click('.name-box button'); g.wait(700); continue
        if a and a['act']=='回想':
            if a['st']['phase']<2: g.hurry(); g.wait(500); stuck=time.time()
            elif not ev("()=>document.querySelector('#place-picks.on button')"): g.wait(600)
            else: g.wait(1200); g.shot('結局'); print('   結局',a['st']); break
            continue
        if a and a['skip'] and a['act']!='動手' and not a['done']: g.wait(500); g.shot('手_'+a['act']) if shot else None; ev("()=>{const a=mishouTest.at();a&&a.skip&&a.skip()}"); g.wait(900); continue
        b=ev("()=>[...document.querySelectorAll('#place-picks.on button,.there.on')].filter(b=>getComputedStyle(b).visibility==='visible'&&!b.classList.contains('leave')).map(b=>(b.querySelector('b span')||b.firstChild).textContent)")
        b=[x for x in b if x not in('再走一次','帶走你的試魂卡','守住霏煙海邊','存成圖片')]
        if b:
            if shot and len(b)>1: g.wait(300); g.shot('選_'+at.replace('/','_'))
            x=R.choice(b); path.append('→'+x); g.btn(x); stuck=time.time(); g.wait(300); continue
        g.hurry(); g.wait(350)
    print('   走過',' '.join(path)); print('   做過',ev("()=>JSON.stringify([mishouTest.hero.做過,mishouTest.hero.看過,mishouTest.who(),mishouTest.trip])")[:700]); return last
if __name__=='__main__':
    A=sys.argv[1:]; J=lambda i: json.loads(A[i]) if len(A)>i and A[i] else {}
    with sync_playwright() as pw: g=Story(pw,A[0]); run(g,A[1],int(A[2]),int(A[3]),J(4),J(5),secs=int(os.environ.get('SECS','85'))); g.end2()
