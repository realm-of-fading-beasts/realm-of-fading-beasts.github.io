"""四種人走進同一個地方，看到的一不一樣。python 四種人.py 尺寸 靈,魔,富,窮 地方,地方 [路上]
有寫「路上」就連「路上遇到的那件事」一起玩；沒寫就直接看那個地方"""
from 自動玩 import *
KIND={'靈':{'碎片':'山'},'魔':{'碎片':'湯','舊':1,'害':{'第三層':1,'第四層':1}},'富':{'碎片':'湯','有錢':1},'窮':{'碎片':'湯'}}
WHO={'靈':'紋靈獸','魔':'懼光魔','富':'有錢的人類','窮':'窮的人類'}
A=sys.argv[1:]; ROAD=len(A)>3
with sync_playwright() as pw:
    g=Story(pw,A[0]); g.ok=[]
    for k in A[1].split(','):
        for z in A[2].split(','):
            g.fresh(); g.ev("()=>localStorage.removeItem('mishou-hero')"); g.fresh(); g.z='四種人'+k   # 上一個人的紀錄要清掉
            g.ev("([o,z,r])=>{Object.assign(mishouTest.trip,{mode:'free',order:[]});Object.assign(mishouTest.hero,{看過:[],門:r?{}:{靈:[3,0],魔:[3,0],富:[3,0],窮:[3,0]}},o);mishouTest.open(z)}",[KIND[k],z,ROAD])
            who=g.ev("()=>mishouTest.who()"); g.chk(f'{k} 是{WHO[k]}',who==WHO[k],who)
            sees=g.ev("()=>document.getElementById('place').dataset.sees"); g.chk(f'{z}：看到的是「{sees}」',sees==('' if z=='闇島' else k))
            if k=='富': g.wait(500); g.shot(z+'_門開一半')
            else: g.wait(250); g.shot(z+'_剛走進來')
            road=g.ev("()=>mishouTest.step()===mishouTest.places[document.getElementById('place').dataset.at].steps.路上")
            g.chk(f'{z}：有沒有遇到路上那件事',road==(ROAD and z!='闇島'),road)
            if road:
                if k!='富': g.act(z+'_路上')
                else: g.wait(2500); g.shot(z+'_路上')
                print('  ',g.say()); g.btn('走進去' if k=='富' else '往前走'); g.wait(1200)
            g.wait(3200); g.hurry(); g.wait(1500); g.shot(z+'_裡面'); print('  ',z,g.say()[:90])
    g.end2()
