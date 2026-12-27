"""鶯仙廟的面具：走到她面前、選一種、按住戴上，看有沒有對準眼洞、十張會不會都輪到。python 十張面具.py 尺寸 喜歡,害怕,看不見 [每種幾次]"""
from 自動玩 import *
A=sys.argv[1:]; N=int(A[2]) if len(A)>2 else 1
with sync_playwright() as pw:
    g=Story(pw,A[0]); g.z='面具'; g.ok=[]; got={}
    for k in A[1].split(','):
        for i in range(N):
            g.fresh(); g.ev("()=>{Object.assign(mishouTest.hero,{碎片:'湯'});mishouTest.open('鶯仙廟');mishouTest.go('鶯仙')}"); g.has({'喜歡':'讓人喜歡','害怕':'讓人害怕','看不見':'看不見我'}[k]); g.btn({'喜歡':'讓人喜歡','害怕':'讓人害怕','看不見':'看不見我'}[k])
            g.until("()=>{const a=mishouTest.at();return a&&a.state&&a.state().phase===1}",9000); g.wait(1300); n=g.ev("()=>document.querySelector('#place-cast .worn').src.split('/').pop()"); got.setdefault(k,[]).append(n); print(k,n,flush=True)
            if i==0 or N>1: g.shot(k+str(i+1)+'_拿著')
            g.down(g.w*.5,g.h*.5); g.wait(2600); g.shot(k+str(i+1)+'_靠近'); g.until("()=>mishouTest.at().state().phase===2",12000); g.up(); g.wait(450); g.shot(k+str(i+1)+'_戴上'); g.wait(2600); g.shot(k+str(i+1)+'_外面')
        g.chk(k+'：一輪不重複',len(set(got[k][:{'喜歡':4,'害怕':3,'看不見':3}[k]]))==min(N,{'喜歡':4,'害怕':3,'看不見':3}[k]),got[k])
    g.end2()
