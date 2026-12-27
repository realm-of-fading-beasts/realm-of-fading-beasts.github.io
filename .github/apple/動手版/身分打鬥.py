"""用身分上場的打鬥，在網頁裡打幾下、拍照。python 身分打鬥.py 尺寸 人:魔|人:蠍|魔:蠍|蠍:魔"""
from play import *
size,who=sys.argv[1:3]
with sync_playwright() as pw:
    g=Game(pw,size); ev=g.p.evaluate; g.z='身分'+who.replace(':','對'); ev("()=>document.getElementById('place').classList.remove('open')")
    ev("()=>{window.TOLD=[];window.addEventListener('message',e=>TOLD.push(e.data&&e.data.mishou));Object.assign(mishouTest.trip,{mode:'free',order:[]});mishouTest.story.save()}"); ev("w=>mishouEnter(w)",'身分:'+who)
    g.until("()=>window.TOLD&&TOLD.includes('fighting')",40000); g.wait(700); g.shot('開始')
    def key(k,x):
        if g.touch: s=min(g.w/1920,g.h/1080); g.p.touchscreen.tap((g.w-1920*s)/2+x*s,(g.h-1080*s)/2+917*s)
        else: g.p.keyboard.press(k)
    for k,x,n in (('1',282,'揮'),('3',1198,'丟'),('4',1656,'擋')):
        key(k,x); (g.wait(1300),g.p.keyboard.press('Space') if not g.touch else g.p.touchscreen.tap(g.w*.5,g.h*.4),g.wait(300),g.p.keyboard.press('Space') if not g.touch else g.p.touchscreen.tap(g.w*.5,g.h*.4),g.wait(3800),key(k,x)) if n=='揮' else None; g.wait(430); g.shot(n+'1'); g.wait(250); g.shot(n+'2'); g.wait(1700); g.shot(n+'對手1'); g.wait(560); g.shot(n+'對手2'); g.wait(2600)
    print(who,size,'訊息',ev("()=>TOLD"),'錯誤',g.errs); g.p.evaluate("()=>document.getElementById('game-back').click()"); g.wait(2500); print('離開以後',ev("()=>[document.getElementById('place').dataset.at,document.getElementById('place').classList.contains('open')]"),'壞字',g.bad); g.b.close()
