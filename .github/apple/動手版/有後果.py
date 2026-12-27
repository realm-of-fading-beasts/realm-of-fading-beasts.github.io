"""前面做過的事，後面有沒有人記得：新面具、聽過名字、有錢人的手、伍航的手套。python 有後果.py 尺寸 面具,名字,手套,石頭"""
from 自動玩 import *
A=sys.argv[1:]; free={"mode":"free","order":[],"at":0,"played":None,"moving":False}
def start(g,hero,at,step):
    g.ev("()=>localStorage.removeItem('mishou-hero')"); g.fresh(); g.ev("([o,t,z,s])=>{Object.assign(mishouTest.trip,t);Object.assign(mishouTest.hero,o);mishouTest.open(z);mishouTest.go(s)}",[{**hero,"門":{"窮":[3,0],"靈":[3,0]}},free,at,step]); g.wait(700)
say=lambda g: g.ev("()=>[...document.querySelectorAll('#place-say p')].map(p=>p.textContent).join('｜')")
def allsaid(g,btn):   # 等按鈕出來，字也全部說完
    g.has(btn); g.wait(500); return say(g)
with sync_playwright() as pw:
    g=Story(pw,A[0]); g.ok=[]
    for part in A[1].split(','):
        g.z='後果'+part
        if part=='面具':
            for kind,word in (('喜歡','笑著'),('害怕','低著頭'),('看不見','沒有一個人回頭')):
                start(g,{"碎片":"湯","新面具":kind},'霧桑','事件'); t=allsaid(g,'衝進去'if False else g.ev("()=>mishouTest.places.霧桑.steps.事件&&(()=>{const s=mishouTest.places.霧桑.steps.事件,p=typeof s.picks==='function'?s.picks():s.picks;return p[0][0]})()")); g.chk(f'{kind}：旁邊的人有反應',word in t,t); g.shot(kind+'_反應') 
            g.ev("()=>mishouTest.go('事件守')"); t0=time.time(); g.act('守'); print('    做這件事花了',round(time.time()-t0,1),'秒'); g.wait(2500); t=say(g); g.chk('做完以後，聲音更小了','更小了' in t,t)
            for i,w in ((1,'分不出'),(2,'很久沒有聽見'),(3,None)):
                g.ev("()=>{mishouTest.hero.做過={};mishouTest.open('古奔');mishouTest.go('事件守')}"); g.act('守',False); g.wait(3800); t=say(g); g.chk(f'第{i+1}次：'+(w or '不再說了'),(w in t) if w else not any(x in t for x in('分不出','更小了','很久沒有')),t)
        if part=='名字':
            start(g,{"碎片":"湯","聽過名字":1},'霧桑','事件守'); g.act('守'); g.wait(3000); t=say(g); g.chk('沒換面具：聽見有人叫他','輕輕地叫了你一聲' in t,t); g.shot('聽見')
        if part=='手套':
            start(g,{"碎片":"湯","手套":1},'霧桑','事件'); p=g.ev("()=>{const s=mishouTest.places.霧桑.steps.事件;return (typeof s.picks==='function'?s.picks():s.picks).map(x=>x[0])"+"}"); t=allsaid(g,p[0]); g.chk('手套還在你的口袋裡','手套還在你的口袋' in t,t); g.shot('手套')
            g.ev("()=>mishouTest.go('事件做')"); g.act('救'); g.wait(3000); t=say(g); g.chk('把手套還給他','把手套還給了他' in t,t); g.chk('手套不在身上了',g.ev("()=>mishouTest.hero.手套")==0); g.shot('還手套')
            start(g,{"碎片":"湯","手套":0},'霧桑','事件做'); g.act('救',False); g.wait(3000); t=say(g); g.chk('沒拿手套就不提手套','手套' not in t,t)
            start(g,{"碎片":"湯","記得他":1,"茶":"壞"},'光丘獎','問他'); g.act('問他'); g.wait(2500); t=say(g); g.chk('問他：說出手的事','機器壓傷' in t,t); g.shot('問他')
        if part=='石頭':
            start(g,{"碎片":"湯","新面具":"害怕","臉":"mask_fear_2","手套":1,"放下":1,"答應":1,"做過":{"第一層":"守"}},'大石前','開始'); t=allsaid(g,'摘下面具'); g.chk('手上沒有武器','沒有武器' in t,t); g.shot('開始'); g.btn('摘下面具'); g.act('摘面具'); print('    面具是',g.ev("()=>{const i=document.querySelector('#place-cast .worn');return i?i.src.split('/').pop():''}")); g.btn('跨過石頭'); g.act('跨過',False); g.wait(1500)
            g.has('把爸爸的手套交給他'); g.shot('孩子'); g.btn('把爸爸的手套交給他'); g.act('給手套'); g.wait(2500); print('   ',say(g)); g.btn('抬起頭'); t=allsaid(g,'閉上眼睛仔細聽'); g.chk('沒有人認得你的臉','認得你的臉' in t,t); g.shot('名字'); g.btn('閉上眼睛仔細聽'); g.act('找聲音'); g.btn('寫下那個名字'); g.wait(1500); g.shot('寫名字')
            start(g,{"碎片":"湯","聽過名字":1,"做過":{"第一層":"守"}},'大石前','名字'); t=allsaid(g,'寫下那個名字'); g.chk('聽過名字的人聽得出是誰','最捨不得的那個人' in t,t); g.shot('聽得出是誰')
    g.end2()
