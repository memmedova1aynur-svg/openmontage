const P = require('pptxgenjs'); const path = require('path');
const p = new P(); p.defineLayout({ name: 'A4L', width: 11.69, height: 8.27 }); p.layout = 'A4L';
const FL = process.env.FLUENT_DIR || path.join(__dirname, 'fl');
const C = { bg: 'FFF8EE', navy: '1B3F65', muted: '7D6E5C', border: 'EADFCB', white: 'FFFFFF', mot: 'FFA62B', der: '3FA968', tet: '3D8BD9', yek: '8E5BC7', coral: 'E5675C', pblue: 'E3EEFB', pora: 'FFEBD2', pgreen: 'E3F4E8', ppur: 'EFE6F9' };
const F = 'Inter', S = p.ShapeType, W = 11.69, H = 8.27, TOPIC = 'Ritmlə yeriş · 2–3 yaş';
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

// footprint pair (drawn): beat marker above
function step(s, x, y, color, left, num) {
  s.addShape(S.ellipse, { x, y: y + (left ? 0.25 : 0), w: 0.42, h: 0.7, fill: { color }, line: { color, width: 0 } });
  s.addShape(S.ellipse, { x: x + 0.06, y: y + (left ? 0.25 : 0) - 0.2, w: 0.3, h: 0.17, fill: { color }, line: { color, width: 0 } });
  if (num) T(s, num, x - 0.2, y + 1.05, 0.82, 0.4, { fontSize: 15, bold: true, color: C.muted, align: 'center' });
}
function beat(s, x, y, d, color) { s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color }, line: { color: C.white, width: 2 } }); T(s, 'dum', x, y, d, d, { fontSize: Math.round(d * 20), bold: true, color: C.white, align: 'center' }); }
const LOOK = (s, notes) => s.addNotes(notes);

// 1 — Cover
{
  const s = page(null, null, null);
  LOOK(s, 'Məşğələ: "Ritmlə yeriş" (Hərəkətlərin inkişafı, 2–3 yaş, 15 dəqiqə).');
  s.addShape(S.ellipse, { x: 5.55, y: 0.65, w: 5.7, h: 5.7, fill: { color: 'FFE9C7' }, line: { color: 'FFE9C7', width: 0 } });
  s.addShape(S.roundRect, { x: 0.7, y: 1.0, w: 2.6, h: 0.42, fill: { color: C.der }, line: { color: C.der }, rectRadius: 0.21 });
  T(s, 'MƏŞĞƏLƏ MATERİALI', 0.7, 1.0, 2.6, 0.42, { fontSize: 12, bold: true, color: C.white, align: 'center', charSpacing: 1 });
  T(s, 'Ritmlə', 0.7, 1.75, 5.2, 1.0, { fontSize: 58, bold: true, color: C.tet });
  T(s, 'yeriş', 0.7, 2.7, 5.2, 1.0, { fontSize: 58, bold: true, color: C.mot });
  T(s, 'Dum-dum, addım-addım!', 0.7, 3.8, 5.2, 0.5, { fontSize: 22, color: C.muted });
  card(s, 0.7, 4.6, 4.6, 0.8); T(s, [{ text: 'Hərəkətlərin inkişafı · ', options: { fontSize: 14, color: C.muted } }, { text: '2–3 yaş', options: { bold: true, fontSize: 20 } }], 0.9, 4.6, 4.4, 0.8);
  ['drum','notes','walking','clap'].forEach((f, i) => icon(s, f, 0.8 + i * 0.95, 5.7, 0.8));
  icon(s, 'drum', 6.25, 1.25, 2.5); icon(s, 'teddy', 8.55, 2.0, 2.3);
  icon(s, 'walking', 6.2, 3.9, 1.9); icon(s, 'girl', 8.9, 4.45, 1.6); icon(s, 'notes', 9.8, 0.85, 1.0);
}
// 2 — Plan
{
  const s = page('Məşğələnin planı', C.navy, 'Bu gün nə edəcəyik?', 'Məşğələ 15 dəqiqədir · 4 mərhələ');
  LOOK(s, 'Motivasiya 2 dəq, Dərketmə 4 dəq, Tətbiqetmə 7 dəq, Yekun 2 dəq. Məşğələ zalda və ya qrup otağının boş hissəsində keçirilir.');
  const st = [['Motivasiya', C.mot, 'teddy', ['Ayıcıq təbil gətirib']], ['Dərketmə', C.der, 'drum', ['Təbil danışır: "dum"', 'Bir "dum" — bir addım', 'Yavaş və tez']], ['Tətbiqetmə', C.tet, 'walking', ['Səs var — addımla', 'Ayıcıq və dovşan kimi', 'Oyun: "Ayıcığa gedək"']], ['Yekun', C.yek, 'trophy', ['Nə öyrəndik?', 'Afərin!']]];
  st.forEach((c, i) => {
    const x = 0.55 + i * 2.67, y = 2.15, w = 2.5, h = 3.55;
    card(s, x, y, w, h); s.addShape(S.rect, { x: x + 0.02, y: y + 0.02, w: w - 0.04, h: 0.12, fill: { color: c[1] }, line: { color: c[1], width: 0 } });
    icon(s, c[2], x + 0.2, y + 0.3, 0.85); numC(s, x + w - 0.75, y + 0.4, 0.5, i + 1, c[1]);
    T(s, c[0], x + 0.2, y + 1.25, w - 0.3, 0.5, { fontSize: 20, bold: true, color: c[1] });
    T(s, c[3].map(t => ({ text: t, options: { bullet: { indent: 14 }, breakLine: true } })), x + 0.2, y + 1.8, w - 0.35, 1.6, { fontSize: 14, valign: 'top', paraSpaceAfter: 5 });
  });
  card(s, 0.55, 5.85, 10.59, 1.75, C.pgreen, 'C5E6CF');
  T(s, [{ text: 'Məqsəd: ', options: { bold: true, color: C.der } }, { text: 'uşaq təbilin səsinə uyğun addımlayır, səs kəsiləndə dayanır, yavaş və tez yerişi fərqləndirir.', options: { breakLine: true } },
    { text: 'Materiallar: ', options: { bold: true, color: C.mot } }, { text: 'təbil və ya dəf, oyuncaq ayı, oyuncaq dovşan, rəngli lent (yol üçün).' }], 0.85, 5.95, 10.0, 1.55, { fontSize: 14, paraSpaceAfter: 6 });
}
// 3 — Motivasiya
{
  const s = page('Motivasiya', C.mot, 'Kim gəldi? Ayıcıq gəldi!', 'Ayıcıq bizə sehrli təbil gətirib.');
  LOOK(s, 'Müəllim ayıcığı gizlətdiyi yerdən çıxarır: "Uşaqlar, bizə kim qonaq gəlib? Ayıcıq! Salam, ayıcıq!" Ayıcığın əlində təbil var. Müəllim təbili yavaşca vurur: "Dum! Dum!" Uşaqlar səsi təkrarlayır. "Ayıcıq istəyir ki, biz də onunla addımlayaq!"');
  card(s, 0.55, 2.15, 4.3, 4.45, C.pora, C.pora);
  icon(s, 'teddy', 0.95, 2.45, 2.4); icon(s, 'drum', 2.85, 3.75, 1.75); icon(s, 'sparkles', 3.9, 2.35, 0.8);
  s.addShape(S.wedgeRoundRectCallout, { x: 0.8, y: 5.15, w: 2.2, h: 0.95, fill: { color: C.white }, line: { color: C.border, width: 1.25 } });
  T(s, 'Dum! Dum!', 0.8, 5.15, 2.2, 0.8, { fontSize: 22, bold: true, color: C.coral, align: 'center' });
  const steps = [['Salamlaşırıq', '"Salam, ayıcıq!" — əl yelləyirik.'], ['Qulaq asırıq', 'Müəllim təbili vurur: "Dum! Dum!"'], ['Təkrarlayırıq', 'Uşaqlar əl çalır və deyir: "Dum! Dum!"']];
  steps.forEach((t, i) => { const y = 2.15 + i * 1.5; card(s, 5.05, y, 6.09, 1.32); numC(s, 5.27, y + 0.33, 0.66, i + 1, C.mot); T(s, t[0], 6.15, y + 0.12, 4.8, 0.5, { fontSize: 20, bold: true }); T(s, t[1], 6.15, y + 0.62, 4.8, 0.6, { fontSize: 15, color: C.muted }); });
  roleStrip(s, 6.75, 'ayıcığı göstərir, təbili yavaşca vurur, uşaqları salamlaşmağa dəvət edir.', 'ayıcığı salamlayır, "dum-dum" deyir, əl çalır.');
}
// 4 — Dərketmə
{
  const s = page('Dərketmə', C.der, 'Təbil danışır: "dum" — addım!', 'Hər "dum" səsində bir addım atırıq.');
  LOOK(s, 'Müəllim yerində dayanıb təbili yavaş vurur və hər vuruşda bir addım atır: "Dum — addım, dum — addım." Sonra uşaqlar yerində ayaqlarını növbə ilə qaldırır. Əvvəlcə yerində, sonra irəli. Ritm yavaş və bərabər olmalıdır.');
  card(s, 0.55, 2.15, 10.59, 2.75);
  icon(s, 'drum', 0.85, 2.45, 1.4); T(s, 'Səs', 0.85, 3.9, 1.4, 0.45, { fontSize: 16, bold: true, color: C.muted, align: 'center' });
  const cols = [C.tet, C.mot, C.der, C.coral];
  for (let i = 0; i < 4; i++) { const x = 3.0 + i * 2.0; beat(s, x + 0.2, 2.4, 0.85, cols[i]); icon(s, 'walking', x + 0.15, 3.4, 0.95); }
  T(s, 'Addım', 0.85, 4.35, 1.4, 0.4, { fontSize: 16, bold: true, color: C.muted, align: 'center' });
  const facts = [['Bir "dum" — bir addım', C.der], ['Səs dayandı — biz də dayanırıq', C.coral]];
  facts.forEach((f, i) => { const x = 0.55 + i * 5.39; card(s, x, 5.1, 5.2, 1.5); s.addShape(S.rect, { x, y: 5.3, w: 0.12, h: 1.1, fill: { color: f[1] }, line: { color: f[1], width: 0 } }); T(s, f[0], x + 0.35, 5.1, 4.7, 1.5, { fontSize: 21, bold: true, color: f[1] }); });
  roleStrip(s, 6.75, 'təbili yavaş, bərabər vurur, özü də addımlayaraq göstərir.', 'əvvəlcə yerində, sonra irəli addımlayır.');
}
// 5 — Dialoq
{
  const s = page('Dərketmə · Dialoq', C.der, 'Gəlin, danışaq!', 'Qısa suallar, qısa cavablar.');
  LOOK(s, '2–3 yaşlı uşaqlar bir-iki sözlə cavab verir; cavabı birlikdə təkrar edin. Cavablar: 1) Təbil. 2) "Dum-dum". 3) Ayıcıq yavaş-yavaş, ağır-ağır yeriyir. 4) Uşaqlar addımlayır, müəllim tərifləyir.');
  icon(s, 'thinking', 10.0, 0.55, 1.05);
  const q = [['Bu nədir?', 'drum'], ['Təbil necə səslənir?', 'notes'], ['Ayıcıq necə yeriyir?', 'teddy'], ['Sən də addımla!', 'walking']];
  q.forEach((t, i) => { const x = 0.55 + (i % 2) * 5.39, y = 2.15 + Math.floor(i / 2) * 2.3, w = 5.2, h = 2.1; card(s, x, y, w, h); numC(s, x + 0.2, y + 0.2, 0.5, i + 1, C.der); icon(s, t[1], x + 0.55, y + 0.55, 1.35); T(s, t[0], x + 2.15, y + 0.3, w - 2.4, 1.5, { fontSize: 22, bold: true }); });
  roleStrip(s, 6.75, 'sual verir, cavabı birlikdə təkrar edir. Cavablar: təbil; dum-dum; yavaş-yavaş.', 'bir-iki sözlə cavab verir, göstərir, addımlayır.');
}
// 6 — Yavaş və tez
{
  const s = page('Dərketmə', C.der, 'Yavaş yeriyirik, tez yeriyirik', 'Təbil yavaş vurur — yavaş, tez vurur — tez addımlayırıq.');
  LOOK(s, 'Müəllim əvvəlcə təbili yavaş vurur: "Tısbağa kimi yavaş-yavaş." Sonra bir az tez: "Dovşan kimi tez-tez." Tez yerişdə qaçmırıq, sadəcə addımlar tezləşir. Hər dəfə 4–6 addım kifayətdir.');
  const cols = [['Yavaş', C.tet, C.pblue, 'turtle', 'Tısbağa kimi: dum ... dum ... dum', 2], ['Tez', C.mot, C.pora, 'rabbit', 'Dovşan kimi: dum-dum-dum-dum', 4]];
  cols.forEach((c, i) => {
    const x = 0.55 + i * 5.39, w = 5.2; card(s, x, 2.15, w, 4.45, c[2], c[2]);
    icon(s, c[3], x + 0.35, 2.4, 1.9); T(s, c[0], x + 2.45, 2.55, 2.5, 0.8, { fontSize: 34, bold: true, color: c[1] });
    T(s, c[4], x + 2.45, 3.35, 2.6, 0.9, { fontSize: 15, color: C.muted });
    for (let k = 0; k < c[5]; k++) beat(s, x + 0.45 + k * (c[5] === 2 ? 2.2 : 1.15), 4.6, 0.8, c[1]);
    if (c[5] === 2) T(s, '. . .', x + 1.5, 4.6, 1.0, 0.8, { fontSize: 26, bold: true, color: c[1], align: 'center' });
  });
  roleStrip(s, 6.75, 'təbili gah yavaş, gah tez vurur, "tısbağa" və "dovşan" deyir.', 'yavaş və tez addımlayır, qaçmır.');
}
// 7 — Möhkəmləndirmə
{
  const s = page('Möhkəmləndirmə', C.tet, 'Biz harada addımlayırıq?', 'Ritmlə yeriş həyatda da lazımdır.');
  LOOK(s, 'Müəllim şəkilləri göstərir və danışır: "Əsgərlər paradda addımlayır. Biz parkda gəzirik. Bağçaya gəlirik. Yolu keçəndə böyüklərin əlindən tutub addımlayırıq." Uşaqlar hər şəkildən sonra yerində 3–4 addım atır.');
  const items = [['guard', 'Əsgərlər paradda'], ['tree', 'Parkda gəzinti'], ['school', 'Bağçaya gəlirik'], ['crossing', 'Yolu keçirik']];
  items.forEach((o, k) => { const x = 0.55 + k * 2.67; card(s, x, 2.15, 2.5, 4.45, [C.pblue, C.pgreen, C.pora, C.ppur][k], [C.pblue, C.pgreen, C.pora, C.ppur][k]); icon(s, o[0], x + 0.35, 2.6, 1.8); T(s, o[1], x + 0.15, 4.7, 2.2, 1.2, { fontSize: 17, bold: true, align: 'center' }); });
  roleStrip(s, 6.75, 'şəkilləri göstərir, qısa danışır, hər şəkildən sonra təbil vurur.', 'şəklə baxır, adını deyir, yerində addımlayır.');
}
// 8 — Tapşırıq 1
{
  const s = page('Tətbiqetmə · Tapşırıq 1', C.tet, 'Səs var — addımla! Səs yoxdur — dayan!', 'Diqqət və qulaq asma oyunu.');
  LOOK(s, 'Müəllim təbili vurur — uşaqlar addımlayır. Təbil susur — uşaqlar dayanır, "heykəl" olur. 3–4 dəfə təkrar edin. Dayanan uşaqları tərifləyin: "Afərin, yaxşı qulaq asdın!"');
  const cards2 = [['drum', 'Səs var', 'Addımlayırıq', C.der, C.pgreen], ['stophand', 'Səs yoxdur', 'Dayanırıq', C.coral, 'FCEBE9']];
  cards2.forEach((c, i) => { const x = 0.55 + i * 5.39, w = 5.2; card(s, x, 2.15, w, 4.45, c[4], c[4]); icon(s, c[0], x + 1.55, 2.4, 2.1); T(s, c[1], x, 4.6, w, 0.7, { fontSize: 30, bold: true, color: c[3], align: 'center' }); T(s, c[2], x, 5.3, w, 0.6, { fontSize: 22, color: C.navy, align: 'center' }); });
  s.addShape(S.rightArrow, { x: 5.6, y: 3.6, w: 0.5, h: 0.5, fill: { color: C.muted }, line: { color: C.muted, width: 0 } });
  roleStrip(s, 6.75, 'təbili vurur və gözlənilmədən dayandırır.', 'səsə qulaq asır, addımlayır, səs kəsiləndə dayanır.');
}
// 9 — Tapşırıq 2
{
  const s = page('Tətbiqetmə · Tapşırıq 2', C.tet, 'Kim kimi yeriyək?', 'Şəklə bax, eyni cür addımla!');
  LOOK(s, 'Müəllim şəkli göstərir (və ya oyuncağı qaldırır). Ayı — ağır-ağır, yavaş addımlar. Dovşan — yüngül, tez addımlar. Tısbağa — çox yavaş. Uşaqlar müşahidə edir, müqayisə edir və göstərir. Sonra müəllim soruşur: "Kim yavaş yeriyir? Kim tez?" Cavab: tısbağa və ayı yavaş, dovşan tez.');
  const a = [['teddy', 'Ayıcıq', 'ağır-ağır', C.mot], ['rabbit', 'Dovşan', 'tez-tez', C.tet], ['turtle', 'Tısbağa', 'yavaş-yavaş', C.der]];
  a.forEach((o, k) => { const x = 0.55 + k * 3.58, w = 3.4; card(s, x, 2.15, w, 4.45); icon(s, o[0], x + 0.7, 2.45, 2.0); T(s, o[1], x, 4.55, w, 0.6, { fontSize: 24, bold: true, color: o[3], align: 'center' }); T(s, o[2], x, 5.15, w, 0.5, { fontSize: 18, color: C.muted, align: 'center' }); });
  roleStrip(s, 6.75, 'şəkli göstərir: "Kim yavaş? Kim tez?" Cavab: tısbağa, ayı yavaş; dovşan tez.', 'heyvan kimi addımlayır, yavaş və tezi fərqləndirir.');
}
// 10 — Oyun
{
  const s = page('Tətbiqetmə · Oyun', C.tet, 'Hərəkətli oyun: "Ayıcığa gedək!"', 'Lent yolu ilə addım-addım · 3–4 dəqiqə');
  LOOK(s, 'Döşəməyə rəngli lentlə düz yol çəkin, sonunda ayıcıq otursun. Uşaqlar növbə ilə (və ya kiçik qrupla) təbilin səsi ilə yol boyu addımlayır. Ayıcığa çatan uşaq onu qucaqlayır və ya "salam" deyir. Səs kəsiləndə dayanırıq.');
  card(s, 0.55, 2.15, 6.2, 4.45, 'F4EEE2', 'E5DAC4');
  s.addShape(S.rect, { x: 0.9, y: 4.35, w: 4.4, h: 0.55, fill: { color: 'FFD9A0' }, line: { color: C.mot, width: 2, dashType: 'dash' } });
  for (let k = 0; k < 5; k++) s.addShape(S.ellipse, { x: 1.05 + k * 0.82, y: 4.42, w: 0.42, h: 0.42, fill: { color: [C.tet, C.der, C.mot, C.coral, C.yek][k] }, line: { color: C.white, width: 1.5 } });
  icon(s, 'walking', 0.95, 3.0, 1.25);
  icon(s, 'teddy', 5.1, 3.25, 1.5); icon(s, 'drum', 0.85, 5.2, 1.1);
  T(s, 'Start', 0.9, 4.9, 1.0, 0.35, { fontSize: 13, bold: true, color: C.muted }); T(s, 'Ayıcıq', 5.1, 4.85, 1.5, 0.35, { fontSize: 14, bold: true, color: C.mot, align: 'center' });
  const r = [['Yola dur', 'Uşaq lentin başında dayanır.'], ['Dum — addım', 'Təbil səsi ilə yol boyu addımlayır.'], ['Ayıcığa çat', '"Salam, ayıcıq!" deyib qucaqlayır.']];
  r.forEach((t, i) => { const y = 2.15 + i * 1.22; card(s, 6.95, y, 4.19, 1.08); numC(s, 7.12, y + 0.25, 0.58, i + 1, C.tet); T(s, t[0], 7.85, y + 0.08, 3.2, 0.45, { fontSize: 18, bold: true }); T(s, t[1], 7.85, y + 0.52, 3.2, 0.45, { fontSize: 14, color: C.muted }); });
  card(s, 6.95, 5.85, 4.19, 0.75, 'FCEBE9', C.coral);
  T(s, 'Qayda: növbə ilə, itələmədən.', 7.15, 5.85, 3.9, 0.75, { fontSize: 15, bold: true, color: C.coral });
  roleStrip(s, 6.75, 'lentlə yol çəkir, ayıcığı yolun sonuna qoyur, təbil vurur.', 'ritmlə addımlayır, ayıcığa çatır, "salam" deyir.');
}
// 11 — Yekun
{
  const s = page('Yekun', C.yek, 'Nə öyrəndik?', 'Birlikdə xatırlayırıq.');
  LOOK(s, 'Müəllim hər sətri göstərir, uşaqlar təkrar edir və ya hərəkətlə göstərir. Refleksiya: "Ayıcıqla addımlamaq xoşunuza gəldi?" Uşaqlar əl çalaraq "hə!" deyir.');
  icon(s, 'bulb', 10.05, 0.55, 1.0);
  const rows = [['Təbil deyir: "dum-dum"', 'drum'], ['Bir "dum" — bir addım', 'walking'], ['Yavaş da, tez də addımlayırıq', 'turtle'], ['Səs yoxdur — dayanırıq', 'stophand']];
  rows.forEach((r, i) => { const y = 2.15 + i * 1.02; card(s, 0.55, y, 10.59, 0.88); icon(s, r[1], 0.85, y + 0.09, 0.7); if (i === 2) icon(s, 'rabbit', 1.55, y + 0.09, 0.7); T(s, r[0], 2.5, y, 8.4, 0.88, { fontSize: 21, bold: true }); });
  T(s, 'Ayıcıqla addımlamaq xoşunuza gəldi?', 0.55, 6.2, 10.59, 0.45, { fontSize: 17, italic: true, color: C.yek });
  roleStrip(s, 6.75, 'hər fikri göstərir, uşaqları adı ilə tərifləyir.', 'təkrar edir, hərəkətlə göstərir, "hə!" deyir.');
}
// 12 — Afərin
{
  const s = page('Afərin!', C.yek, null);
  LOOK(s, 'Məşğələnin sonu. Hamı birlikdə əl çalır: "Dum-dum, addım-addım — biz bacarırıq!" Ayıcıq uşaqlarla vidalaşır: "Sağ olun!"');
  s.addShape(S.ellipse, { x: 5.75, y: 0.75, w: 5.5, h: 5.5, fill: { color: 'F1E7FA' }, line: { color: 'F1E7FA', width: 0 } });
  T(s, 'Afərin!', 0.7, 1.2, 5.0, 1.1, { fontSize: 60, bold: true, color: C.mot });
  T(s, 'Sən ritmlə', 0.7, 2.4, 5.0, 0.7, { fontSize: 32, bold: true });
  T(s, 'addımlayırsan!', 0.7, 3.05, 5.0, 0.7, { fontSize: 32, bold: true, color: C.der });
  card(s, 0.7, 4.35, 4.9, 1.55, C.ppur, C.yek);
  T(s, 'Birlikdə deyək:', 0.95, 4.45, 4.4, 0.4, { fontSize: 14, bold: true, color: C.yek });
  T(s, '"Dum-dum, addım-addım — biz bacarırıq!"', 0.95, 4.85, 4.5, 0.95, { fontSize: 19, bold: true });
  icon(s, 'teddy', 7.4, 1.0, 2.2); icon(s, 'party', 9.6, 1.6, 1.3); icon(s, 'party', 5.95, 1.6, 1.1);
  icon(s, 'boy', 6.3, 3.6, 1.8); icon(s, 'girl', 8.9, 3.8, 1.6); icon(s, 'star', 8.25, 4.9, 0.8);
  icon(s, 'drum', 0.75, 6.2, 0.75); icon(s, 'notes', 1.6, 6.2, 0.75); icon(s, 'clap', 2.45, 6.2, 0.75);
}
p.writeFile({ fileName: path.join(__dirname, '01-ritmle-yeris-2-3-yas.pptx') }).then(() => console.log('ok'));
