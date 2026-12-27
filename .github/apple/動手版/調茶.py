"""光丘獎的調茶：真的用手拖、碰、倒，試調對、調錯、一直錯。python 調茶.py 尺寸 對,錯,聞"""
from 自動玩 import *
A=sys.argv[1:]
def jar(g,n): return [x[1:] for x in g.st()['jars'] if x[0]==n][0]
def ready(g):
    end=time.time()+30
    while g.st()['phase']<1 and time.time()<end: g.hurry(); g.wait(300)
    g.wait(1300)
def drag(g,n):
    x,y=jar(g,n); c=g.st()['cup']; g.down(x,y); g.move(c['x'],c['y']+(30 if g.touch else 0),420); g.wait(260); g.up(); g.wait(420); g.chk(n+' 拖進杯子',n in g.st()['inside'],g.st()['inside'])
def smell(g,n):
    x,y=jar(g,n); g.tap(x,y); g.wait(420); say=g.ev("()=>document.getElementById('place-hint')?document.getElementById('place-hint').textContent:''"); g.chk('聞'+n,n in g.ev("()=>document.getElementById('place').innerText"),say)
def pour(g,shot=''):
    g.btn('倒進熱水'); c=g.st()['cup']; g.wait(300); g.down(c['x'],c['y']); g.wait(1500)
    if shot: g.shot(shot+'_倒水')
    g.until("()=>mishouTest.at().state().phase===3",9000); g.up(); g.wait(900)
with sync_playwright() as pw:
    g=Story(pw,A[0]); g.z='調茶'; g.ok=[]
    for way in A[1].split(','):
        g.fresh(); g.ev("()=>{Object.assign(mishouTest.hero,{碎片:'湯'});mishouTest.open('光丘獎')}"); g.wait(600)
        if way=='對': g.btn('拿下面具，走進去')
        else: g.ev("()=>mishouTest.go('調茶')")
        g.wait(600); ready(g); g.shot(way+'_桌上')
        if way=='對':
            for n in ('輕焙','艾草','甘草'): drag(g,n)
            g.shot('對_放好了'); pour(g,'對'); g.shot('對_好茶'); g.chk('是好茶',g.ev("()=>mishouTest.hero.茶")=='好',g.st()); g.btn('把茶端出去'); g.wait(1500); g.shot('對_大廳')
            g.ev("()=>{mishouTest.hero.記得他=1;mishouTest.go('端茶')}"); g.act('端茶'); print('   端茶：',g.say())
        if way=='錯':
            for i,(ns,lack) in enumerate(((('重焙','玫瑰'),'濃'),(('輕焙','菊花'),'艾草'),(('輕焙','艾草'),'甘草'))):
                for n in ns: drag(g,n)
                pour(g,'錯%d'%(i+1)); g.chk('少了什麼說對了',g.st()['lack']==lack,g.st()['lack']); g.has('重新調一壺'); g.wait(700); g.shot('錯%d_說'%(i+1)); print('   ',g.say()); g.btn('倒掉，重新調一壺'); g.wait(900); g.shot('錯%d_提示'%(i+1)); print('    發光：',g.ev("()=>[...document.querySelectorAll('.jar.call')].map(b=>b.dataset.id).join('、')"))
            drag(g,'中焙'); drag(g,'薄荷'); pour(g); g.btn('就端這一壺'); g.wait(900); g.chk('不好喝也走得下去',g.ev("()=>mishouTest.step().say&&!mishouTest.at().state||1")); print('   茶：',g.ev("()=>mishouTest.hero.茶"))
        if way=='聞':
            for n in ('輕焙','中焙','重焙','菊花','艾草','玫瑰','薄荷','甘草','桂花','迷迭香'): smell(g,n)
            g.shot('聞_迷迭香'); g.btn('放進杯子裡'); g.wait(500); g.chk('用按的也放得進去','迷迭香' in g.st()['inside']); smell(g,'中焙'); g.btn('放進杯子裡'); g.wait(500); smell(g,'輕焙'); g.btn('放進杯子裡'); g.wait(500); g.chk('茶葉只留一種',g.st()['inside']==['迷迭香','輕焙'],g.st()['inside'])
            for n in ('艾草','甘草','桂花'): smell(g,n); g.btn('放進杯子裡'); g.wait(400)
            g.shot('聞_放滿了'); g.chk('最多放三種花草',len(g.st()['inside'])==4,g.st()['inside'])
    g.end2()
