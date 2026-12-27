"""iPhone 上下兩條米白色，哪一種做法才會變暗。APPLE=iphone python 兩條問問.py"""
from 故事 import *
from PIL import Image
WAYS={
 '現在':"()=>1",
 '兩片細條':"()=>{const s=document.createElement('style');s.textContent='.edge{position:fixed;left:0;right:0;height:8px;z-index:9999;background:#070d12;pointer-events:none;display:none}body:has(#place.open) .edge{display:block}';document.head.append(s);for(const k of ['top','bottom']){const d=document.createElement('div');d.className='edge';d.style[k]=0;document.body.append(d)}}",
 '地圖收起來':"()=>{const s=document.createElement('style');s.textContent='body:has(#place.open) #p3{display:none!important}';document.head.append(s)}",
 '底色和標籤':"()=>{const s=document.createElement('style');s.textContent='html:has(#place.open),body:has(#place.open){background:#070d12!important}';document.head.append(s);new MutationObserver(()=>{document.querySelector('meta[name=theme-color]').content=document.getElementById('place').classList.contains('open')?'#070d12':'#020307'}).observe(document.getElementById('place'),{attributes:true,attributeFilter:['class']})}",
 '地圖一直是暗底':"()=>{const s=document.createElement('style');s.textContent='#p3{background-color:#070d12!important}';document.head.append(s)}"}
def bar(g,n):
    g.shot(n); m=Image.open(sorted(OUT.glob(f'兩條_*_{n}.jpg'))[-1]); return m.getpixel((24,24)),m.getpixel((24,m.height-24))
with sync_playwright() as pw:
    g=Story(pw,sys.argv[1] if len(sys.argv)>1 else 'phone'); g.ok=[]
    for n,js in WAYS.items():
        g.fresh(); g.z='兩條'; g.ev(js); g.wait(1500); a=bar(g,n+'_地圖'); g.ev("()=>mishouTest.open('飄雨的那夜')"); g.wait(3500); b=bar(g,n+'_雨夜'); g.ev("()=>document.getElementById('place-back').click()"); g.wait(2500); c=bar(g,n+'_回來')
        print('問',n,'地圖',a,'雨夜',b,'回來',c,flush=True)
    g.b.close()
