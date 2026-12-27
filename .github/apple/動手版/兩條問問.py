"""iPhone 上下兩條米白色，哪一種做法才會變暗。APPLE=iphone python 兩條問問.py"""
from 故事 import *
from PIL import Image
CSS=lambda c:"()=>{const s=document.createElement('style');s.textContent='"+c+"';document.head.append(s)}"
WAYS={'四px':"()=>1", '八px':CSS('.edge{height:8px!important}'), '兩px':CSS('.edge{height:2px!important}')}
def bar(g,n):
    g.shot(n); m=Image.open(sorted(OUT.glob(f'兩條_*_{n}.jpg'))[-1]); return m.getpixel((24,24)),m.getpixel((24,m.height-24))
with sync_playwright() as pw:
    g=Story(pw,sys.argv[1] if len(sys.argv)>1 else 'phone'); g.ok=[]
    for n,js in WAYS.items():
        g.fresh(); g.z='兩條'; g.ev(js); g.wait(1500); a=bar(g,n+'_地圖'); g.ev("()=>mishouTest.open('飄雨的那夜')"); g.wait(3500); b=bar(g,n+'_雨夜'); g.ev("()=>document.getElementById('place-back').click()"); g.wait(2500); c=bar(g,n+'_回來')
        print('問',n,'地圖',a,'雨夜',b,'回來',c,'細條',g.ev("()=>document.querySelectorAll('.edge').length"),flush=True)
        dark=lambda x:max(max(x[0]),max(x[1]))<70
        if n=='四px': g.chk('地圖亮、雨夜暗、回來又變亮',not dark(a) and dark(b) and not dark(c),(a,b,c))
    g.end2()
