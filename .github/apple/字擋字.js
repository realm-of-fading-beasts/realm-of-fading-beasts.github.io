/* 把畫面上看得到的每一行字抓出來，兩兩比對有沒有疊在一起。scope 是現在最上面那一層 */
() => {
  const top = document.querySelector('#game-room.open') || document.querySelector('#place.open') || document.querySelector('#p3.in') || document.querySelector('#p2.in') || document.getElementById('p1');
  const layers = [top];
  const lines = [], bad = [];
  for (const root of new Set(layers.filter(Boolean))) {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      if (!n.textContent.trim()) continue;
      if (n.parentElement.closest('.offer-art')) continue; /* 大姊手上縮小的報紙和疊在一起的書籤是小圖，不是給人讀的字 */
      const ink = getComputedStyle(n.parentElement).color.match(/[\d.]+/g); let a = ink.length > 3 ? +ink[3] : 1, seen = true; /* 透明的字不算 */
      for (let e = n.parentElement; e && e !== document.body; e = e.parentElement) { const c = getComputedStyle(e); a *= +c.opacity; if (c.visibility === 'hidden' || c.display === 'none') { seen = false; break; } }
      if (!seen || a < .25) continue;
      const r = document.createRange(); r.selectNodeContents(n);
      const size = parseFloat(getComputedStyle(n.parentElement).fontSize);
      for (const b of r.getClientRects()) {
        if (b.width < 2) continue;
        const slack = Math.max(0, (b.height - size * 1.05) / 2); /* 只算字本身，不算行距 */
        lines.push({ t:n.textContent.trim().slice(0, 12), x:b.left, y:b.top + slack, X:b.right, Y:b.bottom - slack, n, p:n.parentElement });
      }
    }
  }
  for (let i = 0; i < lines.length; i++) {
    const p = lines[i];
    if (p.x < -1 || p.y < -1 || p.X > innerWidth + 1 || p.Y > innerHeight + 1) bad.push(`字跑出螢幕：${p.t} ${[p.x, p.y, p.X, p.Y].map(Math.round)}`);
    for (let j = i + 1; j < lines.length; j++) {
      const q = lines[j]; if (q.p === p.p && p.p.tagName === 'SPAN') continue;
      const w = Math.min(p.X, q.X) - Math.max(p.x, q.x), h = Math.min(p.Y, q.Y) - Math.max(p.y, q.y);
      if (w > 2 && h > 2) bad.push(`字擋字：${p.t} × ${q.t} 疊 ${Math.round(w)}x${Math.round(h)}`);
    }
    /* 按鈕蓋住別的字 */
    for (const b of document.querySelectorAll('button')) {
      if (b.contains(p.n) || !top.contains(b) && !layers.some(l => l && l.contains(b)) || b.classList.contains('hot') || b.classList.contains('spot')) continue;
      const c = getComputedStyle(b), r = b.getBoundingClientRect(); if (c.visibility === 'hidden' || c.display === 'none' || +c.opacity < .25 || !r.width) continue;
      const w = Math.min(p.X, r.right) - Math.max(p.x, r.left), h = Math.min(p.Y, r.bottom) - Math.max(p.y, r.top);
      if (w > 2 && h > 2) bad.push(`按鈕「${b.textContent.trim().slice(0, 8)}」蓋到字：${p.t}`);
    }
  }
  return { bad:[...new Set(bad)], count:lines.length };
}
