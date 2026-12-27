"""八個地方走一遍，每個地方都走到那件事、選一種。python 自動八處.py 尺寸 地方,地方 種子 [hero JSON]"""
from 自動玩 import *
A=sys.argv[1:]
with sync_playwright() as pw:
    g=Story(pw,A[0]); H={"碎片":"湯","看過":["鶯仙廟","光丘獎","階梯","大石旁"],"鑰匙":1,**(json.loads(A[3]) if len(A)>3 else {})}
    for i,z in enumerate(A[1].split(",")):
        g.fresh() if i else None; last=run(g,z,int(A[2]),40,{**H},{"mode":"free","order":[],"at":0,"played":None,"moving":False},secs=int(os.environ.get('SECS','75')))
        d=g.ev("()=>mishouTest.hero.做過"); g.chk(z+"：走得到那件事，記下來了",z in d,d.get(z)); g.chk(z+"：走得出去",last in("地圖","打鬥"),last)
    g.end2()
