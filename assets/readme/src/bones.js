// 骨头：一条粗线，两头各两个圆。用它拼字，也用它当数据条。
const NS = 'http://www.w3.org/2000/svg';
const el = (n, a, p) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); p && p.append(e); return e; };
// d 是骨干路径；ends 是要画关节的端点 [x, y, 朝外的方向]，接在别的骨头上的那一端不画，字形才干净
function bone(svg, d, ends, w) {
  const g = el('g', { class: 'bone' }, svg), k = w * .72, gap = w * .55, o = svg.OUT || 0;
  const knobs = ends.flatMap(([x, y, t]) => [1, -1].map(s => [x + Math.cos(t) * w * .1 - Math.sin(t) * gap * s, y + Math.sin(t) * w * .1 + Math.cos(t) * gap * s]));
  for (const pass of ['out', 'in']) {
    const more = pass === 'out' ? o : 0, q = el('g', { class: pass }, g);
    el('path', { d, 'stroke-width': w + 2 * more, fill: 'none', 'stroke-linejoin': 'round', 'stroke-linecap': svg.CAP || 'round' }, q);
    for (const [x, y] of knobs) el('circle', { cx: x, cy: y, r: k + more }, q);
  }
  el('path', { d, class: 'shine', 'stroke-width': w * .18, fill: 'none', 'stroke-linecap': 'round' }, g);
  return g;
}
// show：'both' 两端都有关节，'end' 只有终点，'none' 都没有
function line(svg, x1, y1, x2, y2, w, show = 'both') {
  const t = Math.atan2(y2 - y1, x2 - x1), e = [x2, y2, t];
  return bone(svg, `M${x1} ${y1}L${x2} ${y2}`, show === 'both' ? [[x1, y1, t + Math.PI], e] : show === 'end' ? [e] : [], w);
}
// 每个字母：[字宽, 画法]。坐标以字高 h 为单位，竖骨最后画，压在横骨上面
const LETTERS = {
  R: [.52, (s, x, y, h, w) => { line(s, x + h * .22, y + h * .5, x + h * .5, y + h * .985, w, 'end'); bone(s, `M${x} ${y + h * .06}H${x + h * .24}a${h * .225} ${h * .225} 0 0 1 0 ${h * .45}H${x}`, [], w); line(s, x, y, x, y + h, w); }],
  E: [.44, (s, x, y, h, w) => { line(s, x, y + h * .06, x + h * .4, y + h * .06, w, 'end'); line(s, x, y + h * .5, x + h * .32, y + h * .5, w, 'end'); line(s, x, y + h * .94, x + h * .4, y + h * .94, w, 'end'); line(s, x, y, x, y + h, w); }],
  A: [.66, (s, x, y, h, w) => { line(s, x + h * .13, y + h * .66, x + h * .53, y + h * .66, w * .9, 'none'); line(s, x + h * .33, y, x + h * .66, y + h, w, 'end'); line(s, x + h * .33, y, x, y + h, w); }],
  D: [.55, (s, x, y, h, w) => { bone(s, `M${x} ${y + h * .06}H${x + h * .12}c${h * .56} 0 ${h * .56} ${h * .88} 0 ${h * .88}H${x}`, [], w); line(s, x, y, x, y + h, w); }],
  M: [.8, (s, x, y, h, w) => { line(s, x + h * .72, y + h * .04, x + h * .36, y + h * .62, w, 'none'); line(s, x, y + h * .04, x + h * .36, y + h * .62, w, 'end'); line(s, x, y, x, y + h, w); line(s, x + h * .72, y, x + h * .72, y + h, w); }],
};
function word(svg, text, x, y, h, w, gap) { for (const c of text) { const [adv, draw] = LETTERS[c]; draw(svg, x, y, h, w); x += adv * h + gap; } return x - gap; }
