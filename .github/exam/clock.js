/* 快轉考試用的時鐘（只有小考會放進首頁，客人看到的網頁沒有這支）。
   遊戲的步子跟正常一樣，一格約 1/60 秒，只是走得比較快；中間的格子只算不畫。
   圖還在下載的時候走正常速度，「等太久就算沒過」才不會冤枉人，也不會放水。
   __speed(8) 快轉、__speed(1) 正常、__speed(0) 停住（拍照用） */
(() => {
  const W = window, every = W.setInterval.bind(W), frame = W.requestAnimationFrame.bind(W), now = performance.now.bind(performance);
  let v = now(), last = v, n = 1, id = 1, fresh = true, mute = false, frames = new Map(), slept = []; const timers = new Map(), loading = new Map();
  performance.now = () => v;
  W.requestAnimationFrame = f => { frames.set(++id, f); return id; }; W.cancelAnimationFrame = i => { frames.delete(i); };
  const wait = (f, ms, a, again) => { timers.set(++id, { f, a, again, at: v + Math.max(1, +ms || 0), ms: Math.max(4, +ms || 0) }); return id; };
  W.setTimeout = (f, ms, ...a) => wait(f, ms, a, false); W.setInterval = (f, ms, ...a) => wait(f, ms, a, true); W.clearTimeout = W.clearInterval = i => { timers.delete(i); };
  const run = (f, ...a) => { try { typeof f === 'function' ? f.apply(W, a) : (0, eval)(f); } catch (e) { W.reportError ? reportError(e) : console.error(e); } };
  const C = CanvasRenderingContext2D.prototype;
  for (const k of ['fillRect', 'strokeRect', 'clearRect', 'drawImage', 'fill', 'stroke', 'fillText', 'strokeText']) { const real = C[k]; C[k] = function (...a) { if (!(mute && this.canvas.isConnected)) return real.apply(this, a); }; }
  const src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
  Object.defineProperty(HTMLImageElement.prototype, 'src', { ...src, set(x) { src.set.call(this, x); if (this.loading !== 'lazy') loading.set(this, now()); } });
  const get = W.fetch.bind(W); W.fetch = (...a) => { const k = {}; loading.set(k, now()); return get(...a).finally(() => loading.delete(k)); };
  const busy = () => { for (const [k, t] of loading) if (now() - t > 20000 || k.complete) loading.delete(k); return loading.size > 0; };
  function step(d) {
    v += d;
    for (const [i, t] of [...timers].filter(x => x[1].at <= v).sort((a, b) => a[1].at - b[1].at)) { if (!timers.has(i)) continue; if (t.again) t.at = v + t.ms; else timers.delete(i); run(t.f, ...t.a); }
    const q = frames; frames = new Map(); for (const f of q.values()) run(f, v);
  }
  let pace = 1;
  frame(function f() { fresh = true; W.__frames++; if (n === 1) { const t = now(), d = Math.min(t - last, 100); last = t; step(d); } frame(f); });
  every(() => {
    if (n === 1) return; const t = now(), d = Math.min(t - last, 60); last = t; if (!n) return;
    pace = busy() ? 1 : n; let left = d * pace;
    while (left > 0) { const k = Math.min(left, 17); left -= k; mute = !(fresh && left <= 0); step(k); if (now() - t > 80) break; }
    if (!mute) fresh = false; mute = false;
  }, 8);
  const all = () => document.getAnimations ? document.getAnimations() : [];
  const tune = () => { if (n) for (const a of all()) { const k = n === 1 ? 1 : pace; if (a.playbackRate !== k) a.playbackRate = k; } };
  every(tune, 30);
  W.__frames = 0; W.__V = () => v / 1000;
  W.__speed = k => { if (n === 0) { slept.forEach(a => { try { a.play(); } catch (e) {} }); slept = []; } n = k; last = now(); pace = k; if (k === 0) { slept = all().filter(a => a.playState === 'running'); slept.forEach(a => a.pause()); } else tune(); return 1; };
  /* 正常速度下，等了 s 秒，比 s 秒短的滑動早就停了；快轉時要確定它們也真的停了 */
  W.__sliding = s => all().some(a => a.transitionProperty && a.playState === 'running' && a.effect.getComputedTiming().endTime <= s * 1000);
})();
