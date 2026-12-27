"""問這台 Safari：畫布到底能不能畫？哪一種畫得出來"""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "動手版")); from play import *
g = Game(None, "laptop"); ev = g.p.evaluate; g.z = "畫布"
T = """()=>{const out=[];for(const [name,opt] of [['平常',undefined],['不用顯示卡',{willReadFrequently:true}]])for(const n of [64,160,300,900]){const r={name,n};try{const c=document.createElement('canvas');c.width=c.height=n;const q=c.getContext('2d',opt);q.fillStyle='#ff0000';q.fillRect(0,0,n,n);
try{const p=q.createPattern(c,'repeat');r.pattern=p?'可以':'空的'}catch(e){r.pattern=e.name}
try{const d=document.createElement('canvas');d.width=d.height=n;const w=d.getContext('2d',opt);w.drawImage(c,0,0);r.copy=[...w.getImageData(5,5,1,1).data].join(',')}catch(e){r.copy=e.name}
try{r.read=[...q.getImageData(5,5,1,1).data].join(',')}catch(e){r.read=e.name}
try{r.url=c.toDataURL().length}catch(e){r.url=e.name}}catch(e){r.bad=String(e)}out.push(r)}return JSON.stringify(out)}"""
for r in json.loads(ev(T)): print("畫布", r, flush=True)
print("顯示卡", ev("()=>{const c=document.createElement('canvas'),g=c.getContext('webgl2')||c.getContext('webgl');if(!g)return '沒有';const e=g.getExtension('WEBGL_debug_renderer_info');return g.getParameter(e?e.UNMASKED_RENDERER_WEBGL:g.RENDERER)}"), flush=True)
ev("()=>{mishouTest.open('飄雨的那夜');const s=document.createElement('div');s.id='TT';s.style.cssText='position:fixed;left:20px;top:120px;z-index:99;display:flex;gap:12px';for(const o of [undefined,{willReadFrequently:true}]){const c=document.createElement('canvas');c.width=c.height=160;const q=c.getContext('2d',o);q.fillStyle='#ff3030';q.fillRect(0,0,160,160);s.append(c)}document.body.append(s)}")
time.sleep(4); g.shot("紅方塊"); print("雨的那層", ev("()=>{const c=document.getElementById('place-air'),q=c.getContext('2d'),d=q.getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)n+=d[i]>0;return [c.width,c.height,n]}"), flush=True); time.sleep(2); g.shot("讀過以後"); g.b.close()
