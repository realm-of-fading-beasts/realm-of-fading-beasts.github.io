"""一般畫布整張不能用的電腦（雲端的新款 Mac），雨和巴士窗框還畫不畫得出來。python 畫布保險.py 尺寸 壞|好"""
from 故事 import *
size,how=sys.argv[1:3]
RAIN="()=>{const c=document.getElementById('place-air'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)n+=d[i]>0;return n}"
BREAK="""{const P=HTMLCanvasElement.prototype,G=P.getContext,C=CanvasRenderingContext2D.prototype;const bad=new WeakSet();window.BAD=0;window.SOFT=0;
P.getContext=function(k,o){const c=G.apply(this,arguments);if(k==='2d'&&c){if(o&&o.willReadFrequently)window.SOFT++;else if(!bad.has(c)){bad.add(c);window.BAD++}}return c};
for(const n of ['createPattern','drawImage','getImageData','fillRect','fill','stroke']){const f=C[n];C[n]=function(...a){if(bad.has(this)){if(n==='createPattern'||n==='getImageData')throw new DOMException('The object is in an invalid state.','InvalidStateError');return}return f.apply(this,a)}}}"""
with sync_playwright() as pw:
    g=Story(pw,size); g.z='保險'+how; g.ok=[]
    if how=='壞': g.p.add_init_script(BREAK)
    g.fresh(); g.z='保險'+how
    native=g.ev("()=>HTMLCanvasElement.prototype.getContext.toString().includes('native code')")
    if how=='真': print('問 這台的畫布', '正常，沒有換' if native else '壞的，已經換成另一種', flush=True)
    elif how=='好': g.chk('正常的電腦：什麼都沒有換',native,native)
    else: g.chk('壞掉的電腦：換成另一種畫布',g.ev("()=>SOFT")>3 and g.ev("()=>BAD")<=1,g.ev("()=>[SOFT,BAD]"))
    g.ev("()=>{Object.assign(mishouTest.hero,{碎片:'湯'});mishouTest.open('飄雨的那夜');mishouTest.go('掉了')}"); g.wait(2500); n=g.ev(RAIN); g.chk('雨畫得出來',n>500,n); g.shot('雨')
    g.ev("()=>mishouTest.go('車上')"); g.wait(3500); n=g.ev(RAIN); g.chk('巴士窗框畫得出來',n>20000,n); g.shot('巴士'); g.end2()
