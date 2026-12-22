const P = require('pptxgenjs'); const path = require('path');
const p = new P(); p.defineLayout({ name: 'A4L', width: 11.69, height: 8.27 }); p.layout = 'A4L';
const FL = process.env.FLUENT_DIR || path.join(__dirname, 'fl'); // Fluent 3D PNG qovluğu
const C = { bg: 'FFF8EE', navy: '1B3F65', muted: '7D6E5C', border: 'EADFCB', white: 'FFFFFF', mot: 'FFA62B', der: '3FA968', tet: '3D8BD9', yek: '8E5BC7', coral: 'E5675C', pblue: 'E3EEFB', pora: 'FFEBD2', pgreen: 'E3F4E8', ppur: 'EFE6F9' };
const F = 'Inter', S = p.ShapeType, W = 11.69, H = 8.27, TOPIC = 'Kvadrat və dairə · 4–5 yaş';
let n = 0;
const T = (s, t, x, y, w, h, o = {}) => s.addText(t, Object.assign({ x, y, w, h, fontFace: F, fontSize: 16, color: C.navy, valign: 'middle', margin: 0 }, o));
const card = (s, x, y, w, h, fill = C.white, line = C.border) => s.addShape(S.roundRect, { x, y, w, h, fill: { color: fill }, line: { color: line, width: 1.25 }, rectRadius: 0.2 });
const icon = (s, f, x, y, d) => s.addImage({ path: path.join(FL, f + '.png'), x, y, w: d, h: d });
function page(stage, color, title, sub) {
  const s = p.addSlide(); n++; s.background = { color: C.bg };
  if (stage) { const w = 0.5 + stage.length * 0.12; s.addShape(S.roundRect, { x: 0.55, y: 0.38, w, h: 0.38, fill: { color }, line: { color }, rectRadius: 0.19 }); T(s, stage.toUpperCase(), 0.55, 0.38, w, 0.38, { fontSize: 12, bold: true, color: C.white, align: 'center', charSpacing: 1 }); }
  if (title) T(s, title, 0.55, 0.85, 10.6, 0.75, { fontSize: 32, bold: true });
  if (sub) T(s, sub, 0.55, 1.58, 10.6, 0.4, { fontSize: 16, color: C.muted });
  s.addShape(S.line, { x: 0.55, y: H - 0.5, w: W - 1.1, h: 0, line: { color: C.border, width: 1 } });
  T(s, TOPIC, 0.55, H - 0.45, 6, 0.3, { fontSize: 11, color: C.muted });
  T(s, String(n), W - 1.55, H - 0.45, 1, 0.3, { fontSize: 11, color: C.muted, align: 'right' });
  return s;
}
function roleStrip(s, y, teacher, child) {
  card(s, 0.55, y, 5.2, 0.95, C.pblue, 'C9DDF5'); card(s, 5.94, y, 5.2, 0.95, C.pgreen, 'C5E6CF');
  icon(s, 'teacher', 0.68, y + 0.12, 0.7); icon(s, 'girl', 6.07, y + 0.12, 0.7);
  T(s, [{ text: 'Müəllim: ', options: { bold: true, color: C.tet } }, { text: teacher }], 1.5, y, 4.1, 0.95, { fontSize: 14 });
  T(s, [{ text: 'Uşaq: ', options: { bold: true, color: C.der } }, { text: child }], 6.89, y, 4.1, 0.95, { fontSize: 14 });
}
// ---- flat geometric shapes (exact, sharp) ----
const SQ = (s, x, y, d, color, border) => s.addShape(S.rect, { x, y, w: d, h: d, fill: { color }, line: { color: border || color, width: 2.5 } });
const CI = (s, x, y, d, color, border) => s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color }, line: { color: border || color, width: 2.5 } });
const DSQ = (s, x, y, d) => s.addShape(S.rect, { x, y, w: d, h: d, fill: { color: C.white }, line: { color: 'A9B9CC', width: 1.75, dashType: 'dash' } });
const DCI = (s, x, y, d) => s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color: C.white }, line: { color: 'D9B48A', width: 1.75, dashType: 'dash' } });
const BLUE = '7DB3EE', BLUE_D = '3D7CC9', ORA = 'FFB65C', ORA_D = 'E08A1E';
function dot(s, x, y, d, num, color) { s.addShape(S.ellipse, { x: x - d / 2, y: y - d / 2, w: d, h: d, fill: { color }, line: { color: C.white, width: 2 } }); if (num) T(s, String(num), x - d / 2, y - d / 2, d, d, { fontSize: Math.round(d * 30), bold: true, color: C.white, align: 'center' }); }
function numC(s, x, y, d, num, color) { s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color }, line: { color, width: 0 } }); T(s, String(num), x, y, d, d, { fontSize: Math.round(d * 28), bold: true, color: C.white, align: 'center' }); }

// 1 — Cover
{
  const s = page(null, null, null);
  s.addShape(S.ellipse, { x: 5.55, y: 0.65, w: 5.7, h: 5.7, fill: { color: 'FFE9C7' }, line: { color: 'FFE9C7', width: 0 } });
  s.addShape(S.roundRect, { x: 0.7, y: 1.0, w: 2.6, h: 0.42, fill: { color: C.der }, line: { color: C.der }, rectRadius: 0.21 });
  T(s, 'MƏŞĞƏLƏ MATERİALI', 0.7, 1.0, 2.6, 0.42, { fontSize: 12, bold: true, color: C.white, align: 'center', charSpacing: 1 });
  T(s, 'Kvadrat', 0.7, 1.75, 5.2, 1.0, { fontSize: 56, bold: true, color: C.tet });
  T(s, 'və dairə', 0.7, 2.7, 5.2, 1.0, { fontSize: 56, bold: true, color: C.mot });
  T(s, 'Kvadratın dairədən fərqi nədir?', 0.7, 3.8, 5.2, 0.5, { fontSize: 20, color: C.muted });
  card(s, 0.7, 4.65, 2.6, 0.8); T(s, [{ text: 'Yaş qrupu: ', options: { fontSize: 14, color: C.muted } }, { text: '4–5 yaş', options: { bold: true, fontSize: 20 } }], 0.9, 4.65, 2.4, 0.8);
  SQ(s, 0.75, 5.8, 0.75, BLUE, BLUE_D); CI(s, 1.75, 5.8, 0.75, ORA, ORA_D); SQ(s, 2.75, 5.8, 0.75, 'A8DDB5', C.der); CI(s, 3.75, 5.8, 0.75, 'D9C3F2', C.yek);
  icon(s, 'blue_square_3d', 6.3, 1.35, 2.4); icon(s, 'red_circle_3d', 8.45, 2.35, 2.4);
  icon(s, 'boy', 6.0, 4.05, 1.9); icon(s, 'girl', 8.95, 4.45, 1.7);
  icon(s, 'star', 9.95, 0.85, 0.9); icon(s, 'sparkles', 5.55, 3.4, 0.75);
}
// 2 — Plan
{
  const s = page('Məşğələnin planı', C.navy, 'Bu gün nə edəcəyik?', 'Məşğələ 4 mərhələdən ibarətdir · təxminən 20–25 dəqiqə');
  const st = [['Motivasiya', C.mot, 'gift', ['Sehrli qutu']], ['Dərketmə', C.der, 'bulb', ['Kvadratla tanışlıq', 'Düşünək, danışaq', 'Kvadrat və dairənin fərqi']], ['Tətbiqetmə', C.tet, 'puzzle', ['Ətrafımızda fiqurlar', '2 didaktik tapşırıq', 'Oyun: "Evinə qaç!"']], ['Yekun', C.yek, 'trophy', ['Nə öyrəndik?', 'Afərin!']]];
  st.forEach((c, i) => {
    const x = 0.55 + i * 2.67, y = 2.15, w = 2.5, h = 3.55;
    card(s, x, y, w, h); s.addShape(S.rect, { x: x + 0.02, y: y + 0.02, w: w - 0.04, h: 0.12, fill: { color: c[1] }, line: { color: c[1], width: 0 } });
    icon(s, c[2], x + 0.2, y + 0.3, 0.85); numC(s, x + w - 0.75, y + 0.4, 0.5, i + 1, c[1]);
    T(s, c[0], x + 0.2, y + 1.25, w - 0.3, 0.5, { fontSize: 20, bold: true, color: c[1] });
    T(s, c[3].map(t => ({ text: t, options: { bullet: { indent: 14 }, breakLine: true } })), x + 0.2, y + 1.8, w - 0.35, 1.6, { fontSize: 14, valign: 'top', paraSpaceAfter: 5 });
  });
  card(s, 0.55, 5.85, 10.59, 1.75, C.pgreen, 'C5E6CF');
  T(s, [{ text: 'Məqsəd: ', options: { bold: true, color: C.der } }, { text: 'uşaq kvadratı və dairəni tanıyır, adını deyir, fərqini izah edir (künc, tərəf, diyirlənmə) və ətrafda belə əşyaları tapır.', options: { breakLine: true } },
    { text: 'Materiallar: ', options: { bold: true, color: C.mot } }, { text: 'sehrli qutu, kağızdan kvadrat və dairələr (müxtəlif rəng və ölçüdə), halqa, rəngli lent, fiqur kartları.' }], 0.85, 5.95, 10.0, 1.55, { fontSize: 14, paraSpaceAfter: 6 });
}
// 3 — Motivasiya
{
  const s = page('Motivasiya', C.mot, 'Sehrli qutuda nə var?', 'Qutuda gizlənən fiqurları əlimizlə tapırıq.');
  card(s, 0.55, 2.15, 4.3, 4.45, C.pora, C.pora);
  icon(s, 'gift', 1.3, 3.0, 2.8); icon(s, 'sparkles', 3.75, 2.45, 0.9); icon(s, 'sparkles', 0.8, 2.4, 0.7);
  SQ(s, 1.05, 5.75, 0.6, BLUE, BLUE_D); T(s, '?', 1.85, 5.65, 0.6, 0.75, { fontSize: 30, bold: true, color: C.mot, align: 'center' }); CI(s, 2.65, 5.75, 0.6, ORA, ORA_D); T(s, '?', 3.45, 5.65, 0.6, 0.75, { fontSize: 30, bold: true, color: C.mot, align: 'center' });
  const steps = [['Qulaq as', 'Müəllim qutunu silkələyir: "Qutuda kim gizlənib?"'], ['Toxun və tap', 'Uşaq gözünü yumur, fiquru əli ilə yoxlayır: "Küncü var?"'], ['Adını de', '"Bu kvadratdır!" və ya "Bu dairədir!"']];
  steps.forEach((t, i) => { const y = 2.15 + i * 1.5; card(s, 5.05, y, 6.09, 1.32); numC(s, 5.27, y + 0.33, 0.66, i + 1, C.mot); T(s, t[0], 6.15, y + 0.12, 4.8, 0.5, { fontSize: 20, bold: true }); T(s, t[1], 6.15, y + 0.62, 4.8, 0.6, { fontSize: 15, color: C.muted }); });
  roleStrip(s, 6.75, 'qutunu silkələyir, sirli səslə soruşur, fiqurları bir-bir göstərir.', 'əli ilə toxunur, təxmin edir, fiqurun adını deyir.');
}
// 4 — Dərketmə: kvadrat
{
  const s = page('Dərketmə', C.der, 'Tanış olaq: bu — kvadratdır!', 'Kvadratın küncləri və tərəfləri var.');
  card(s, 0.55, 2.15, 4.6, 4.45);
  const x0 = 1.45, y0 = 2.95, d = 2.8;
  s.addShape(S.rect, { x: x0, y: y0, w: d, h: d, fill: { color: 'CFE2F8' }, line: { color: C.tet, width: 5 } });
  [[x0, y0], [x0 + d, y0], [x0 + d, y0 + d], [x0, y0 + d]].forEach((c, i) => dot(s, c[0], c[1], 0.52, i + 1, C.mot));
  const facts = [['4 küncü var', 'Küncləri sayırıq: bir, iki, üç, dörd.', C.mot], ['4 tərəfi var', 'Tərəflər düzdür və hamısı eyni uzunluqdadır.', C.tet], ['Kvadrat diyirlənmir', 'Künclər ona mane olur.', C.coral]];
  facts.forEach((f, i) => { const y = 2.15 + i * 1.5; card(s, 5.4, y, 5.74, 1.32); s.addShape(S.rect, { x: 5.4, y: y + 0.2, w: 0.12, h: 0.92, fill: { color: f[2] }, line: { color: f[2], width: 0 } }); T(s, f[0], 5.75, y + 0.15, 5.2, 0.5, { fontSize: 22, bold: true, color: f[2] }); T(s, f[1], 5.75, y + 0.65, 5.2, 0.5, { fontSize: 16, color: C.muted }); });
  roleStrip(s, 6.75, 'barmağı ilə kvadratın tərəflərini izləyir, küncləri sayır.', 'havada kvadrat çəkir, küncləri birlikdə sayır.');
}
// 5 — Dialoq
{
  const s = page('Dərketmə · Dialoq', C.der, 'Gəlin, düşünək və danışaq!', 'Hər suala düşünmək üçün vaxt veririk.');
  icon(s, 'thinking', 10.0, 0.55, 1.05);
  const q = [
    ['Kvadratın neçə küncü var?', (x, y) => { SQ(s, x + 0.15, y + 0.15, 1.0, BLUE, BLUE_D); [[0, 0], [1, 0], [1, 1], [0, 1]].forEach(c => dot(s, x + 0.15 + c[0], y + 0.15 + c[1], 0.24, null, C.mot)); }],
    ['Dairənin küncü varmı?', (x, y) => { CI(s, x + 0.1, y + 0.1, 1.1, ORA, ORA_D); T(s, '?', x + 0.1, y + 0.1, 1.1, 1.1, { fontSize: 32, bold: true, color: C.white, align: 'center' }); }],
    ['Hansı diyirlənir: kvadrat, yoxsa dairə?', (x, y) => { CI(s, x + 0.05, y + 0.35, 0.65, ORA, ORA_D); SQ(s, x + 0.8, y + 0.4, 0.55, BLUE, BLUE_D); s.addShape(S.line, { x: x, y: y + 1.1, w: 1.4, h: 0, line: { color: C.muted, width: 2 } }); }],
    ['Kvadratın tərəfləri eynidir, yoxsa fərqli?', (x, y) => { const a = x + 0.2, b = y + 0.15, d = 1.0; [[a, b, d, 0, C.coral], [a + d, b, 0, d, C.der], [a, b + d, d, 0, C.mot], [a, b, 0, d, C.tet]].forEach(l => s.addShape(S.line, { x: l[0], y: l[1], w: l[2], h: l[3], line: { color: l[4], width: 5 } })); }],
  ];
  q.forEach((t, i) => { const x = 0.55 + (i % 2) * 5.39, y = 2.15 + Math.floor(i / 2) * 2.3, w = 5.2, h = 2.1; card(s, x, y, w, h); numC(s, x + 0.2, y + 0.2, 0.5, i + 1, C.der); t[1](x + 0.35, y + 0.75); T(s, t[0], x + 2.0, y + 0.3, w - 2.25, 1.5, { fontSize: 19, bold: true }); });
  roleStrip(s, 6.75, 'sual verir, cavabı göstərməyi xahiş edir. Cavablar: 4; yox; dairə; eynidir.', 'düşünür, cavab verir, əli ilə göstərir.');
}
// 6 — Fərqlər
{
  const s = page('Dərketmə', C.der, 'Kvadrat və dairə: fərqləri', 'Kvadrat və dairəni müqayisə edirik.');
  card(s, 0.55, 2.15, 10.59, 4.45);
  SQ(s, 6.05, 2.35, 0.85, BLUE, BLUE_D); T(s, 'Kvadrat', 5.55, 3.25, 1.85, 0.45, { fontSize: 18, bold: true, color: C.tet, align: 'center' });
  CI(s, 8.6, 2.35, 0.85, ORA, ORA_D); T(s, 'Dairə', 8.1, 3.25, 1.85, 0.45, { fontSize: 18, bold: true, color: C.mot, align: 'center' });
  const rows = [['Küncü var', true, false], ['Tərəfləri düzdür', true, false], ['Diyirlənir', false, true]];
  rows.forEach((r, i) => { const y = 3.85 + i * 0.88; if (i % 2 === 0) s.addShape(S.rect, { x: 0.75, y, w: 10.19, h: 0.8, fill: { color: 'FBF6EC' }, line: { color: 'FBF6EC', width: 0 } }); T(s, r[0], 1.05, y, 4.3, 0.8, { fontSize: 20, bold: true }); icon(s, r[1] ? 'check' : 'cross', 6.2, y + 0.1, 0.6); icon(s, r[2] ? 'check' : 'cross', 8.75, y + 0.1, 0.6); });
  icon(s, 'magnifier', 1.0, 2.4, 1.1); T(s, 'Diqqətlə baxaq!', 2.25, 2.4, 3.2, 1.1, { fontSize: 22, bold: true, color: C.der });
  roleStrip(s, 6.75, 'kvadratı və dairəni masada diyirlətməyə çalışır, küncləri göstərir.', 'müşahidə edir: "Dairə diyirləndi, kvadrat diyirlənmədi!"');
}
// 7 — Ətrafımızda
{
  const s = page('Möhkəmləndirmə', C.tet, 'Ətrafımızda kvadrat və dairə', 'Hansı əşya kvadrata, hansı dairəyə bənzəyir?');
  const cols = [['Kvadrata bənzəyir', C.tet, C.pblue, BLUE, BLUE_D, SQ, [['window_3d', 'Pəncərə'], ['package', 'Qutu'], ['frame', 'Şəkil çərçivəsi']]], ['Dairəyə bənzəyir', C.mot, C.pora, ORA, ORA_D, CI, [['mantelpiece_clock_3d', 'Saat'], ['cookie', 'Peçenye'], ['coin', 'Sikkə']]]];
  cols.forEach((c, i) => {
    const x = 0.55 + i * 5.39, w = 5.2; card(s, x, 2.15, w, 4.45, c[2], c[2]);
    c[5](s, x + 0.35, 2.4, 0.5, c[3], c[4]); T(s, c[0], x + 1.05, 2.3, 4, 0.7, { fontSize: 22, bold: true, color: c[1] });
    c[6].forEach((o, k) => { const cx = x + 0.25 + k * 1.65; card(s, cx, 3.25, 1.5, 2.95); icon(s, o[0], cx + 0.15, 3.55, 1.2); T(s, o[1], cx + 0.05, 4.95, 1.4, 1.0, { fontSize: 15, bold: true, align: 'center' }); });
  });
  roleStrip(s, 6.75, 'qrupda kvadrat və dairə formalı əşyaları göstərir.', 'otaqda belə əşyalar tapır, adını deyir.');
}
// 8 — Tapşırıq 1
{
  const s = page('Tətbiqetmə · Tapşırıq 1', C.tet, 'Hər fiquru evinə apar!', 'Kvadratlar Kvadratın evinə, dairələr Dairənin evinə.');
  const house = (x, title, col, pf, sh, empty) => { card(s, x, 2.15, 3.3, 4.45, pf, pf); icon(s, 'house', x + 0.2, 2.3, 1.0); T(s, title, x + 1.3, 2.3, 1.95, 1.0, { fontSize: 19, bold: true, color: col }); for (let k = 0; k < 4; k++) empty(s, x + 0.55 + (k % 2) * 1.25, 3.65 + Math.floor(k / 2) * 1.35, 0.95); };
  house(0.55, 'Kvadratın evi', C.tet, C.pblue, SQ, DSQ);
  house(7.84, 'Dairənin evi', C.mot, C.pora, CI, DCI);
  card(s, 4.0, 2.15, 3.69, 4.45);
  const mix = [['s', 4.3, 2.45, 0.85, BLUE, BLUE_D], ['c', 5.55, 2.4, 0.7, ORA, ORA_D], ['s', 6.6, 2.55, 0.65, 'A8DDB5', C.der], ['c', 4.4, 3.8, 0.95, 'F6A8B8', C.coral], ['s', 5.75, 3.6, 0.7, 'FFE08A', 'D9A400'], ['c', 6.6, 3.95, 0.8, 'D9C3F2', C.yek], ['c', 4.55, 5.25, 0.65, '9ED8E0', '2E9AAE'], ['s', 5.65, 5.05, 0.95, 'F6A8B8', C.coral]];
  mix.forEach(m => (m[0] === 's' ? SQ : CI)(s, m[1], m[2], m[3], m[4], m[5]));
  roleStrip(s, 6.75, 'fiqurları masaya səpir: "Bu fiqur kimin evinə gedir?"', 'fiquru götürür, adını deyir və evinə aparır (4 kvadrat, 4 dairə).');
}
// 9 — Tapşırıq 2
{
  const s = page('Tətbiqetmə · Tapşırıq 2', C.tet, 'Fərqli olanı tap və say!', 'Müşahidə edirik, müqayisə edirik.');
  card(s, 0.55, 2.15, 5.6, 4.45);
  T(s, 'Hansı fiqur artıqdır?', 0.85, 2.3, 5.0, 0.55, { fontSize: 20, bold: true });
  const rowA = 's s c s', rowB = 'c c c s';
  [rowA, rowB].forEach((r, i) => { const y = 3.15 + i * 1.6; T(s, i ? 'B' : 'A', 0.85, y, 0.5, 0.95, { fontSize: 22, bold: true, color: C.tet }); r.split(' ').forEach((t, k) => (t === 's' ? SQ(s, 1.45 + k * 1.15, y + 0.05, 0.85, BLUE, BLUE_D) : CI(s, 1.45 + k * 1.15, y + 0.05, 0.85, ORA, ORA_D))); });
  card(s, 6.35, 2.15, 4.79, 4.45);
  T(s, 'Robotu say!', 6.6, 2.3, 4.3, 0.55, { fontSize: 20, bold: true });
  const rx = 7.05; s.addShape(S.line, { x: rx + 0.75, y: 2.95, w: 0, h: 0.3, line: { color: C.muted, width: 3 } });
  SQ(s, rx + 0.25, 3.25, 1.0, 'CFE2F8', BLUE_D); CI(s, rx + 0.38, 3.48, 0.3, ORA, ORA_D); CI(s, rx + 0.82, 3.48, 0.3, ORA, ORA_D);
  SQ(s, rx, 4.3, 1.5, BLUE, BLUE_D); CI(s, rx + 0.05, 5.85, 0.55, ORA, ORA_D); CI(s, rx + 0.9, 5.85, 0.55, ORA, ORA_D);
  const ask = (y, sh, txt) => { sh(s, 8.95, y + 0.12, 0.45, sh === SQ ? BLUE : ORA, sh === SQ ? BLUE_D : ORA_D); T(s, txt, 9.5, y, 1.0, 0.7, { fontSize: 17, bold: true }); s.addShape(S.roundRect, { x: 10.35, y: y + 0.05, w: 0.6, h: 0.6, fill: { color: C.white }, line: { color: C.muted, width: 1.5, dashType: 'dash' }, rectRadius: 0.1 }); };
  ask(3.5, SQ, 'Neçə?'); ask(4.6, CI, 'Neçə?');
  roleStrip(s, 6.75, '"Hansı artıqdır? Niyə?" Cavablar: A — dairə, B — kvadrat. Robotda 2 kvadrat, 4 dairə.', 'fərqli fiquru göstərir, səbəbini deyir, fiqurları sayır.');
}
// 10 — Oyun
{
  const s = page('Tətbiqetmə · Oyun', C.tet, 'Didaktik oyun: "Evinə qaç!"', 'Hərəkətli oyun · 3–4 dəqiqə');
  card(s, 0.55, 2.15, 5.6, 4.45, 'F4EEE2', 'E5DAC4');
  s.addShape(S.ellipse, { x: 0.85, y: 2.75, w: 2.2, h: 2.2, fill: { color: 'FFF3E0' }, line: { color: C.mot, width: 7 } });
  s.addShape(S.rect, { x: 3.65, y: 2.75, w: 2.2, h: 2.2, fill: { color: 'EAF2FC' }, line: { color: C.tet, width: 7 } });
  T(s, 'Dairə evi', 0.85, 5.05, 2.2, 0.4, { fontSize: 16, bold: true, color: C.mot, align: 'center' }); T(s, 'Kvadrat evi', 3.65, 5.05, 2.2, 0.4, { fontSize: 16, bold: true, color: C.tet, align: 'center' });
  icon(s, 'running', 1.4, 3.35, 1.1); icon(s, 'child', 4.25, 3.35, 1.0);
  T(s, 'Halqa = dairə, lent = kvadrat', 0.55, 5.6, 5.6, 0.6, { fontSize: 14, color: C.muted, align: 'center' });
  const r = [['Kartı göstər', 'Müəllim kvadrat və ya dairə kartını qaldırır.'], ['Evinə qaç!', 'Uşaqlar o fiqurun evinə qaçır.'], ['Çətinləşdir', 'Müəllim kartsız, yalnız adını deyir.']];
  r.forEach((t, i) => { const y = 2.15 + i * 1.22; card(s, 6.35, y, 4.79, 1.08); numC(s, 6.55, y + 0.25, 0.58, i + 1, C.tet); T(s, t[0], 7.35, y + 0.08, 3.65, 0.45, { fontSize: 18, bold: true }); T(s, t[1], 7.35, y + 0.52, 3.65, 0.45, { fontSize: 14, color: C.muted }); });
  card(s, 6.35, 5.85, 4.79, 0.75, 'FCEBE9', C.coral);
  T(s, 'Qayda: növbə ilə, itələmədən oynayırıq.', 6.55, 5.85, 4.5, 0.75, { fontSize: 15, bold: true, color: C.coral });
  roleStrip(s, 6.75, 'döşəmədə halqa və lentlə iki "ev" qurur, kartları göstərir.', 'fiquru tanıyır, doğru evə qaçır, adını yüksək səslə deyir.');
}
// 11 — Yekun
{
  const s = page('Yekun', C.yek, 'Nə öyrəndik?', 'Əsas fikirləri xatırlayırıq.');
  icon(s, 'bulb', 10.05, 0.55, 1.0);
  const rows = [
    ['Kvadratın 4 küncü və 4 eyni tərəfi var', (x, y) => { SQ(s, x, y, 0.6, BLUE, BLUE_D); [[0, 0], [1, 0], [1, 1], [0, 1]].forEach(c => dot(s, x + c[0] * 0.6, y + c[1] * 0.6, 0.18, null, C.mot)); }],
    ['Dairənin küncü yoxdur, o yumrudur', (x, y) => CI(s, x, y, 0.6, ORA, ORA_D)],
    ['Dairə diyirlənir, kvadrat diyirlənmir', (x, y) => { CI(s, x - 0.1, y + 0.1, 0.45, ORA, ORA_D); SQ(s, x + 0.45, y + 0.15, 0.4, BLUE, BLUE_D); }],
    ['Ətrafımızda kvadrat və dairə çoxdur', (x, y) => { icon(s, 'window_3d', x - 0.12, y - 0.05, 0.62); icon(s, 'mantelpiece_clock_3d', x + 0.5, y - 0.05, 0.62); }],
  ];
  rows.forEach((r, i) => { const y = 2.15 + i * 1.02; card(s, 0.55, y, 10.59, 0.88); r[1](0.95, y + 0.14); T(s, r[0], 2.35, y, 8.5, 0.88, { fontSize: 20, bold: true }); });
  T(s, 'Evdə hansı kvadrat və dairə formalı əşyaları tapacaqsan?', 0.55, 6.2, 10.59, 0.45, { fontSize: 17, italic: true, color: C.yek });
  roleStrip(s, 6.75, 'hər fikri soruşur, uşaqları dinləyir, tərifləyir.', 'öyrəndiklərini öz sözləri ilə danışır.');
}
// 12 — Afərin
{
  const s = page('Afərin!', C.yek, null);
  s.addShape(S.ellipse, { x: 5.75, y: 0.75, w: 5.5, h: 5.5, fill: { color: 'F1E7FA' }, line: { color: 'F1E7FA', width: 0 } });
  T(s, 'Afərin!', 0.7, 1.2, 5.0, 1.1, { fontSize: 60, bold: true, color: C.mot });
  T(s, 'Sən kvadratı və', 0.7, 2.4, 5.0, 0.7, { fontSize: 30, bold: true });
  T(s, 'dairəni tanıyırsan!', 0.7, 3.05, 5.0, 0.7, { fontSize: 30, bold: true, color: C.der });
  card(s, 0.7, 4.35, 4.9, 1.55, C.ppur, C.yek);
  T(s, 'Birlikdə deyək:', 0.95, 4.45, 4.4, 0.4, { fontSize: 14, bold: true, color: C.yek });
  T(s, '"Kvadratın küncü var, dairə yumru-yumrudur!"', 0.95, 4.85, 4.5, 0.95, { fontSize: 19, bold: true });
  icon(s, 'trophy', 7.45, 1.0, 2.1); icon(s, 'party', 9.6, 1.6, 1.3); icon(s, 'party', 5.95, 1.6, 1.1);
  icon(s, 'boy', 6.3, 3.6, 1.8); icon(s, 'girl', 8.9, 3.8, 1.6); icon(s, 'star', 8.25, 4.9, 0.8);
  icon(s, 'blue_square_3d', 0.75, 6.25, 0.7); icon(s, 'red_circle_3d', 1.55, 6.25, 0.7); icon(s, 'clap', 2.35, 6.25, 0.7);
}
p.writeFile({ fileName: path.join(__dirname, 'kvadrat-ve-daire-4-5-yas.pptx') }).then(() => console.log('ok'));
