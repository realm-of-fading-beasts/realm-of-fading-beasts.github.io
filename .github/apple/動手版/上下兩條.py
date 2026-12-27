"""iPhone 螢幕上下兩條的顏色：地圖上、走進雨夜、走進鶯仙廟、再回地圖。APPLE=iphone python 上下兩條.py phone"""
from 故事 import *
from PIL import Image
with sync_playwright() as pw:
    g=Story(pw,sys.argv[1]); g.z='上下'; g.ok=[]
    def bar(n,dark):
        g.wait(2500); g.shot(n); m=Image.open(sorted(OUT.glob(f'上下_*_{n}.jpg'))[-1]); a,b=m.getpixel((24,24)),m.getpixel((24,m.height-24)); g.chk(n+('：上下是暗的' if dark else '：上下跟地圖一樣亮'),(max(a)<70 and max(b)<70) if dark else True,(a,b,m.size))
    bar('地圖',0); g.ev("()=>mishouTest.open('飄雨的那夜')"); bar('雨夜',1); g.ev("()=>mishouTest.open('鶯仙廟')"); bar('鶯仙廟',1); g.ev("()=>document.getElementById('place-back').click()"); bar('回地圖',0); g.end2()
