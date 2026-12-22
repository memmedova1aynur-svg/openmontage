// Data-driven generator: node gen.js spec.json outDir  ->  <slug>.pptx (then soffice -> PDF)
// Icons: Fluent Emoji 3D names (e.g. "Teddy bear"); fetched by fetch-icons.sh into $FLUENT_DIR.
const P = require('pptxgenjs'); const path = require('path'); const fs = require('fs');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const OUT = process.argv[3] || '.';
const FL = process.env.FLUENT_DIR || path.join(__dirname, 'fl');
const p = new P(); p.defineLayout({ name: 'A4L', width: 11.69, height: 8.27 }); p.layout = 'A4L';
const C = { bg: 'FFF8EE', navy: '1B3F65', muted: '7D6E5C', border: 'EADFCB', white: 'FFFFFF', mot: 'FFA62B', der: '3FA968', tet: '3D8BD9', yek: '8E5BC7', coral: 'E5675C', pblue: 'E3EEFB', pora: 'FFEBD2', pgreen: 'E3F4E8', ppur: 'EFE6F9', ppink: 'FCEBE9' };
const PAST = [C.pblue, C.pgreen, C.pora, C.ppur]; const ACC0 = [C.tet, C.der, C.mot, C.yek]; const ACC = spec.neutralLabels ? [C.navy, C.navy, C.navy, C.navy] : ACC0;
const F = 'Inter', S = p.ShapeType, W = 11.69, H = 8.27;
const TOPIC = `${spec.title} · ${spec.age}`;
let n = 0; const missing = new Set();
const T = (s, t, x, y, w, h, o = {}) => s.addText(t, Object.assign({ x, y, w, h, fontFace: F, fontSize: 16, color: C.navy, valign: 'middle', margin: 0, fit: 'shrink' }, o));
const card = (s, x, y, w, h, fill = C.white, line = C.border) => s.addShape(S.roundRect, { x, y, w, h, fill: { color: fill }, line: { color: line, width: 1.25 }, rectRadius: 0.2 });
const file = name => { const sn = name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, ''); const f = path.join(FL, sn + '.png'); return fs.existsSync(f) ? f : null; };
function icon(s, name, x, y, d) { let f = name && file(name); if (!f) { if (name) missing.add(name); f = file('Glowing star'); } if (f) s.addImage({ path: f, x, y, w: d, h: d }); }
const numC = (s, x, y, d, num, color) => { s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color }, line: { color, width: 0 } }); T(s, String(num), x, y, d, d, { fontSize: Math.round(d * 28), bold: true, color: C.white, align: 'center' }); };
function page(stage, color, title, sub, notes) {
  const s = p.addSlide(); n++; s.background = { color: C.bg };
  if (stage) { const w = 0.5 + stage.length * 0.12; s.addShape(S.roundRect, { x: 0.55, y: 0.38, w, h: 0.38, fill: { color }, line: { color }, rectRadius: 0.19 }); T(s, stage.toUpperCase(), 0.55, 0.38, w, 0.38, { fontSize: 12, bold: true, color: C.white, align: 'center', charSpacing: 1 }); }
  if (title) T(s, title, 0.55, 0.85, 9.4, 0.75, { fontSize: 30, bold: true });
  if (sub) T(s, sub, 0.55, 1.58, 9.4, 0.4, { fontSize: 16, color: C.muted });
  s.addShape(S.line, { x: 0.55, y: H - 0.5, w: W - 1.1, h: 0, line: { color: C.border, width: 1 } });
  T(s, TOPIC, 0.55, H - 0.45, 7, 0.3, { fontSize: 11, color: C.muted });
  T(s, String(n), W - 1.55, H - 0.45, 1, 0.3, { fontSize: 11, color: C.muted, align: 'right' });
  if (notes) s.addNotes(notes);
  return s;
}
function roles(s, o) {
  const y = 6.75; card(s, 0.55, y, 5.2, 0.95, C.pblue, 'C9DDF5'); card(s, 5.94, y, 5.2, 0.95, C.pgreen, 'C5E6CF');
  icon(s, 'Teacher', 0.68, y + 0.12, 0.7); icon(s, 'Girl', 6.07, y + 0.12, 0.7);
  T(s, [{ text: 'Müəllim: ', options: { bold: true, color: C.tet } }, { text: o.teacher }], 1.5, y, 4.1, 0.95, { fontSize: 13.5 });
  T(s, [{ text: 'Uşaq: ', options: { bold: true, color: C.der } }, { text: o.child }], 6.89, y, 4.1, 0.95, { fontSize: 13.5 });
}
const corner = (s, ic) => ic && icon(s, ic, 10.05, 0.55, 1.05);
function steps3(s, x, w, items, color) { items.forEach((t, i) => { const y = 2.15 + i * 1.5; card(s, x, y, w, 1.32); numC(s, x + 0.22, y + 0.33, 0.66, i + 1, color); T(s, t[0], x + 1.1, y + 0.12, w - 1.3, 0.5, { fontSize: 19, bold: true }); T(s, t[1], x + 1.1, y + 0.62, w - 1.3, 0.6, { fontSize: 14.5, color: C.muted }); }); }
function iconCards(s, items, opt = {}) { // [icon,title,text?]
  const k = items.length, gap = 0.18, w = (10.59 - gap * (k - 1)) / k;
  items.forEach((o, i) => { const x = 0.55 + i * (w + gap), fill = opt.pastel ? PAST[i % 4] : C.white; card(s, x, 2.15, w, 4.45, fill, opt.pastel ? fill : C.border); const d = Math.min(1.9, w - 0.6); icon(s, o[0], x + (w - d) / 2, 2.45, d); T(s, o[1], x + 0.15, 4.5, w - 0.3, 0.7, { fontSize: o[2] ? 21 : 18, bold: true, align: 'center', color: o[2] ? ACC[i % 4] : C.navy }); if (o[2]) T(s, o[2], x + 0.2, 5.2, w - 0.4, 1.2, { fontSize: 15, color: C.muted, align: 'center', valign: 'top' }); });
}
const L = spec;
// 1 Cover
{ const s = page(null, null, null, null, `Məşğələ: "${L.title}" (${L.section}, ${L.age}, ${L.minutes || 15} dəqiqə).`); const c = L.cover;
  s.addShape(S.ellipse, { x: 5.55, y: 0.65, w: 5.7, h: 5.7, fill: { color: c.blob || 'FFE9C7' }, line: { color: c.blob || 'FFE9C7', width: 0 } });
  s.addShape(S.roundRect, { x: 0.7, y: 1.0, w: 2.6, h: 0.42, fill: { color: C.der }, line: { color: C.der }, rectRadius: 0.21 });
  T(s, 'MƏŞĞƏLƏ MATERİALI', 0.7, 1.0, 2.6, 0.42, { fontSize: 12, bold: true, color: C.white, align: 'center', charSpacing: 1 });
  T(s, c.line1, 0.7, 1.7, 5.0, 1.05, { fontSize: c.size || 50, bold: true, color: C.tet });
  T(s, c.line2 || '', 0.7, 2.7, 5.0, 1.05, { fontSize: c.size || 50, bold: true, color: C.mot });
  T(s, c.sub, 0.7, 3.85, 5.0, 0.6, { fontSize: 20, color: C.muted });
  card(s, 0.7, 4.65, 4.7, 0.8); T(s, [{ text: L.section + ' · ', options: { fontSize: 13, color: C.muted } }, { text: L.age, options: { bold: true, fontSize: 20 } }], 0.9, 4.65, 4.5, 0.8);
  (c.row || []).slice(0, 4).forEach((f, i) => icon(s, f, 0.8 + i * 0.95, 5.7, 0.8));
  const ic = c.icons; icon(s, ic[0], 6.25, 1.25, 2.5); icon(s, ic[1], 8.55, 2.0, 2.3); if (ic[2]) icon(s, ic[2], 6.2, 3.9, 1.9); if (ic[3]) icon(s, ic[3], 8.9, 4.45, 1.6); icon(s, c.deco || 'Sparkles', 9.8, 0.85, 1.0); }
// 2 Plan
{ const s = page('Məşğələnin planı', C.navy, 'Bu gün nə edəcəyik?', `Məşğələ ${L.minutes || 15} dəqiqədir · 4 mərhələ`, L.plan.notes); const st = L.plan.stages;
  const names = ['Motivasiya', 'Dərketmə', 'Tətbiqetmə', 'Yekun'], cols = [C.mot, C.der, C.tet, C.yek];
  names.forEach((nm, i) => { const x = 0.55 + i * 2.67, y = 2.15, w = 2.5, h = 3.55; card(s, x, y, w, h); s.addShape(S.rect, { x: x + 0.02, y: y + 0.02, w: w - 0.04, h: 0.12, fill: { color: cols[i] }, line: { color: cols[i], width: 0 } });
    icon(s, L.plan.icons[i], x + 0.2, y + 0.3, 0.85); numC(s, x + w - 0.75, y + 0.4, 0.5, i + 1, cols[i]); T(s, nm, x + 0.2, y + 1.25, w - 0.3, 0.5, { fontSize: 20, bold: true, color: cols[i] });
    T(s, st[i].map(t => ({ text: t, options: { bullet: { indent: 14 }, breakLine: true } })), x + 0.2, y + 1.8, w - 0.35, 1.6, { fontSize: 14, valign: 'top', paraSpaceAfter: 5 }); });
  card(s, 0.55, 5.85, 10.59, 1.75, C.pgreen, 'C5E6CF');
  T(s, [{ text: 'Məqsəd: ', options: { bold: true, color: C.der } }, { text: L.plan.goal, options: { breakLine: true } }, { text: 'Materiallar: ', options: { bold: true, color: C.mot } }, { text: L.plan.materials }], 0.85, 5.95, 10.0, 1.55, { fontSize: 14, paraSpaceAfter: 6 }); }
// 3 Motivasiya
{ const m = L.motivation, s = page('Motivasiya', C.mot, m.title, m.sub, m.notes);
  card(s, 0.55, 2.15, 4.3, 4.45, C.pora, C.pora); icon(s, m.scene[0], 0.95, 2.45, 2.4); if (m.scene[1]) icon(s, m.scene[1], 2.85, 3.75, 1.75); icon(s, m.scene[2] || 'Sparkles', 3.9, 2.35, 0.8);
  if (m.bubble) { s.addShape(S.wedgeRoundRectCallout, { x: 0.8, y: 5.15, w: 2.3, h: 0.95, fill: { color: C.white }, line: { color: C.border, width: 1.25 } }); T(s, m.bubble, 0.85, 5.15, 2.2, 0.8, { fontSize: 18, bold: true, color: C.coral, align: 'center' }); }
  steps3(s, 5.05, 6.09, m.steps, C.mot); roles(s, m); }
// 4 Dərketmə
{ const d = L.concept, s = page('Dərketmə', C.der, d.title, d.sub, d.notes); corner(s, d.corner);
  const k = d.visual.length, w = 10.59; card(s, 0.55, 2.15, w, 2.75); const cw = w / k;
  d.visual.forEach((v, i) => { const x = 0.55 + i * cw; icon(s, v[0], x + (cw - 1.55) / 2, 2.3, 1.55); T(s, v[1], x + 0.1, 3.95, cw - 0.2, 0.75, { fontSize: 17, bold: true, align: 'center', color: ACC[i % 4] }); });
  d.facts.slice(0, 2).forEach((f, i) => { const x = 0.55 + i * 5.39, col = [C.der, C.coral][i]; card(s, x, 5.1, 5.2, 1.5); s.addShape(S.rect, { x, y: 5.3, w: 0.12, h: 1.1, fill: { color: col }, line: { color: col, width: 0 } }); T(s, f, x + 0.35, 5.1, 4.7, 1.5, { fontSize: 19, bold: true, color: L.neutralLabels ? C.navy : col }); });
  roles(s, d); }
// 5 Dialoq
{ const d = L.dialog, s = page('Dərketmə · Dialoq', C.der, d.title || 'Gəlin, danışaq!', d.sub || 'Qısa suallar, qısa cavablar.', d.notes); corner(s, 'Thinking face');
  d.q.slice(0, 4).forEach((t, i) => { const x = 0.55 + (i % 2) * 5.39, y = 2.15 + Math.floor(i / 2) * 2.3, w = 5.2, h = 2.1; card(s, x, y, w, h); numC(s, x + 0.2, y + 0.2, 0.5, i + 1, C.der); icon(s, t[1], x + 0.55, y + 0.55, 1.35); T(s, t[0], x + 2.15, y + 0.3, w - 2.4, 1.5, { fontSize: 20, bold: true }); });
  roles(s, d); }
// 6 Davam (compare 2–3 columns)
{ const d = L.more, s = page('Dərketmə', C.der, d.title, d.sub, d.notes); const k = d.cols.length, gap = 0.19, w = (10.59 - gap * (k - 1)) / k;
  d.cols.forEach((c, i) => { const x = 0.55 + i * (w + gap), fill = PAST[i % 4]; card(s, x, 2.15, w, 4.45, fill, fill); const id = k === 2 ? 1.9 : 1.6; icon(s, c[0], x + (k === 2 ? 0.35 : (w - id) / 2), 2.4, id);
    if (k === 2) { T(s, c[1], x + 2.45, 2.5, w - 2.6, 0.9, { fontSize: 28, bold: true, color: ACC[i] }); T(s, c[2], x + 0.4, 4.45, w - 0.8, 1.9, { fontSize: 18, color: C.navy, valign: 'top' }); }
    else { T(s, c[1], x + 0.15, 4.1, w - 0.3, 0.6, { fontSize: 22, bold: true, color: ACC[i], align: 'center' }); T(s, c[2], x + 0.25, 4.75, w - 0.5, 1.6, { fontSize: 15.5, color: C.navy, align: 'center', valign: 'top' }); } });
  roles(s, d); }
// 7 Möhkəmləndirmə
{ const d = L.life, s = page('Möhkəmləndirmə', C.tet, d.title, d.sub, d.notes); iconCards(s, d.items, { pastel: true }); roles(s, d); }
// 8 Tapşırıq 1
{ const d = L.task1, s = page('Tətbiqetmə · Tapşırıq 1', C.tet, d.title, d.sub, d.notes); corner(s, d.corner); iconCards(s, d.cards); roles(s, d); }
// 9 Tapşırıq 2
{ const d = L.task2, s = page('Tətbiqetmə · Tapşırıq 2', C.tet, d.title, d.sub, d.notes); corner(s, d.corner); iconCards(s, d.cards, { pastel: true }); roles(s, d); }
// 10 Oyun
{ const g = L.game, s = page('Tətbiqetmə · Oyun', C.tet, g.title, g.sub, g.notes);
  card(s, 0.55, 2.15, 6.2, 4.45, 'F4EEE2', 'E5DAC4'); const sc = g.scene; icon(s, sc[0], 0.9, 2.5, 2.3); if (sc[1]) icon(s, sc[1], 3.6, 2.4, 2.4); if (sc[2]) icon(s, sc[2], 1.2, 4.75, 1.4); if (sc[3]) icon(s, sc[3], 4.6, 4.85, 1.3);
  if (g.caption) T(s, g.caption, 0.75, 6.1, 5.8, 0.4, { fontSize: 13, color: C.muted, align: 'center' });
  g.steps.forEach((t, i) => { const y = 2.15 + i * 1.22; card(s, 6.95, y, 4.19, 1.08); numC(s, 7.12, y + 0.25, 0.58, i + 1, C.tet); T(s, t[0], 7.85, y + 0.08, 3.2, 0.45, { fontSize: 17, bold: true }); T(s, t[1], 7.85, y + 0.52, 3.2, 0.5, { fontSize: 13.5, color: C.muted }); });
  card(s, 6.95, 5.85, 4.19, 0.75, C.ppink, C.coral); T(s, 'Qayda: ' + g.rule, 7.15, 5.85, 3.9, 0.75, { fontSize: 14, bold: true, color: C.coral }); roles(s, g); }
// 11 Yekun
{ const d = L.summary, s = page('Yekun', C.yek, 'Nə öyrəndik?', 'Birlikdə xatırlayırıq.', d.notes); corner(s, 'Light bulb');
  d.rows.slice(0, 4).forEach((r, i) => { const y = 2.15 + i * 1.02; card(s, 0.55, y, 10.59, 0.88); icon(s, r[1], 0.85, y + 0.09, 0.7); if (r[2]) icon(s, r[2], 1.55, y + 0.09, 0.7); T(s, r[0], 2.5, y, 8.4, 0.88, { fontSize: 20, bold: true }); });
  T(s, d.question, 0.55, 6.2, 10.59, 0.45, { fontSize: 17, italic: true, color: C.yek }); roles(s, d); }
// 12 Afərin
{ const f = L.final, s = page('Afərin!', C.yek, null, null, f.notes);
  s.addShape(S.ellipse, { x: 5.75, y: 0.75, w: 5.5, h: 5.5, fill: { color: 'F1E7FA' }, line: { color: 'F1E7FA', width: 0 } });
  T(s, 'Afərin!', 0.7, 1.2, 5.0, 1.1, { fontSize: 60, bold: true, color: C.mot }); T(s, f.line1, 0.7, 2.4, 5.0, 0.7, { fontSize: 30, bold: true }); T(s, f.line2, 0.7, 3.05, 5.0, 0.7, { fontSize: 30, bold: true, color: C.der });
  card(s, 0.7, 4.35, 4.9, 1.55, C.ppur, C.yek); T(s, 'Birlikdə deyək:', 0.95, 4.45, 4.4, 0.4, { fontSize: 14, bold: true, color: C.yek }); T(s, f.chant, 0.95, 4.85, 4.5, 0.95, { fontSize: 18, bold: true });
  icon(s, f.hero || 'Trophy', 7.4, 1.0, 2.2); icon(s, 'Party popper', 9.6, 1.6, 1.3); icon(s, 'Party popper', 5.95, 1.6, 1.1);
  icon(s, 'Boy', 6.3, 3.6, 1.8); icon(s, 'Girl', 8.9, 3.8, 1.6); icon(s, 'Glowing star', 8.25, 4.9, 0.8);
  (f.row || []).slice(0, 3).forEach((r, i) => icon(s, r, 0.75 + i * 0.85, 6.2, 0.75)); }
if (missing.size) console.error('MISSING ICONS: ' + [...missing].join(', '));
p.writeFile({ fileName: path.join(OUT, L.slug + '.pptx') }).then(() => console.log('ok ' + L.slug));
