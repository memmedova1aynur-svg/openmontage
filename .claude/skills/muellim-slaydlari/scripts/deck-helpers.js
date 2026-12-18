const pptxgen = require('pptxgenjs');
const path = require('path');
const D = __dirname;
const pptx = new pptxgen();
pptx.layout = 'LAYOUT_WIDE'; // 13.333 x 7.5
pptx.title = 'BAŞLIQ';

const C = { bg: 'FAF3E6', navy: '1B3F65', muted: '7D6E5C', border: 'E8DCC8', white: 'FFFFFF',
  mot: 'FFA62B', der: '3FA968', tet: '3D8BD9', yek: '8E5BC7', coral: 'E5675C',
  red: 'E5484D', yellow: 'F7C531', blue: '3D8BD9', green: '3FA968', purple: '8E5BC7', brown: '8A5A2B' };
const F = 'Inter';
const FOOTER = 'Məşğələ adı · yaş qrupu'; // hər dərs üçün dəyiş
const S = pptx.ShapeType;
let n = 0;

function base(stageName, stageColor, title, notes) {
  const s = pptx.addSlide();
  n++;
  s.background = { color: C.bg };
  if (stageName) {
    const pw = Math.max(2.0, 0.5 + stageName.length * 0.135);
    s.addShape(S.roundRect, { x: 0.6, y: 0.4, w: pw, h: 0.42, fill: { color: stageColor }, line: { color: stageColor }, rectRadius: 0.21 });
    s.addText(stageName.toUpperCase(), { x: 0.6, y: 0.4, w: pw, h: 0.42, fontFace: F, fontSize: 13, bold: true, color: C.white, align: 'center', valign: 'middle', charSpacing: 1 });
  }
  if (title) s.addText(title, { x: 0.6, y: 0.9, w: 12.1, h: 0.85, fontFace: F, fontSize: 34, bold: true, color: C.navy, valign: 'middle', margin: 0 });
  s.addShape(S.line, { x: 0.6, y: 7.0, w: 12.13, h: 0, line: { color: C.border, width: 1 } });
  s.addText(FOOTER, { x: 0.6, y: 7.03, w: 6, h: 0.35, fontFace: F, fontSize: 11, color: C.muted, margin: 0 });
  s.addText(String(n), { x: 11.73, y: 7.03, w: 1, h: 0.35, fontFace: F, fontSize: 11, color: C.muted, align: 'right', margin: 0 });
  if (notes) s.addNotes(notes);
  return s;
}
function card(s, x, y, w, h, opt = {}) {
  s.addShape(S.roundRect, { x, y, w, h, fill: { color: opt.fill || C.white }, line: { color: opt.line || C.border, width: opt.lw || 1.25, dashType: opt.dash }, rectRadius: 0.18 });
}
function txt(s, t, x, y, w, h, o = {}) {
  s.addText(t, Object.assign({ x, y, w, h, fontFace: F, fontSize: 18, color: C.navy, valign: 'middle', margin: 0 }, o));
}
// ---- counting objects (native shapes, exact counts) ----
function ball(s, x, y, d, color, faded) {
  s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color, transparency: faded ? 75 : 0 }, line: faded ? { color, width: 2, dashType: 'dash' } : { color, width: 0 } });
  if (!faded) s.addShape(S.ellipse, { x: x + d * 0.2, y: y + d * 0.15, w: d * 0.28, h: d * 0.2, fill: { color: C.white, transparency: 45 }, line: { color: C.white, width: 0, transparency: 100 } });
}
function apple(s, x, y, d, faded) {
  const t = faded ? 75 : 0;
  s.addShape(S.rect, { x: x + d * 0.47, y: y - d * 0.16, w: d * 0.07, h: d * 0.24, fill: { color: C.brown, transparency: t }, line: { color: C.brown, width: 0, transparency: 100 } });
  s.addShape(S.ellipse, { x: x + d * 0.55, y: y - d * 0.17, w: d * 0.3, h: d * 0.15, fill: { color: C.green, transparency: t }, line: { color: C.green, width: 0, transparency: 100 } });
  s.addShape(S.ellipse, { x, y, w: d, h: d * 0.92, fill: { color: C.red, transparency: t }, line: faded ? { color: C.red, width: 2, dashType: 'dash' } : { color: C.red, width: 0 } });
  if (!faded) s.addShape(S.ellipse, { x: x + d * 0.18, y: y + d * 0.15, w: d * 0.22, h: d * 0.16, fill: { color: C.white, transparency: 50 }, line: { color: C.white, width: 0, transparency: 100 } });
}
function star(s, x, y, d, color = C.yellow, faded) {
  s.addShape(S.star5, { x, y, w: d, h: d, fill: { color, transparency: faded ? 80 : 0 }, line: { color: faded ? color : 'E0A800', width: faded ? 2 : 1, dashType: faded ? 'dash' : 'solid' } });
}
function balloon(s, x, y, d, color, faded) {
  const t = faded ? 75 : 0;
  s.addShape(S.line, { x: x + d / 2, y: y + d * 1.18, w: 0, h: d * 0.55, line: { color: C.muted, width: 1.5, transparency: faded ? 60 : 0, dashType: faded ? 'dash' : 'solid' } });
  s.addShape(S.triangle, { x: x + d * 0.42, y: y + d * 1.1, w: d * 0.16, h: d * 0.1, fill: { color, transparency: t }, line: { color, width: 0, transparency: 100 } });
  s.addShape(S.ellipse, { x, y, w: d, h: d * 1.15, fill: { color, transparency: t }, line: faded ? { color, width: 2, dashType: 'dash' } : { color, width: 0 } });
  if (!faded) s.addShape(S.ellipse, { x: x + d * 0.2, y: y + d * 0.18, w: d * 0.22, h: d * 0.28, fill: { color: C.white, transparency: 50 }, line: { color: C.white, width: 0, transparency: 100 } });
}
function emptySlot(s, x, y, d) {
  s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color: C.white }, line: { color: C.muted, width: 2, dashType: 'dash' } });
  txt(s, '?', x, y, d, d, { fontSize: d * 34, bold: true, color: C.muted, align: 'center' });
}
function numCircle(s, x, y, d, num, color) {
  s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color }, line: { color, width: 0 } });
  txt(s, String(num), x, y, d, d, { fontSize: Math.round(d * 30), bold: true, color: C.white, align: 'center' });
}
function numCard(s, x, y, w, h, num, color) {
  card(s, x, y, w, h, { line: color, lw: 2 });
  txt(s, String(num), x, y, w, h, { fontSize: Math.round(h * 34), bold: true, color, align: 'center' });
}
function img(s, file, x, y, h, wOverH) {
  const w = h * wOverH;
  s.addShape(S.roundRect, { x: x - 0.08, y: y - 0.08, w: w + 0.16, h: h + 0.16, fill: { color: C.white }, line: { color: C.border, width: 1 }, rectRadius: 0.2 });
  s.addImage({ path: path.join(D, file), x, y, w, h });
}


// ---- Slaydları buradan aşağı əlavə et, məs.:
// { const s = base('Motivasiya', C.mot, 'Başlıq', 'Müəllim qeydi...'); ball(s, 1, 2, 1, C.red); }
// Sonda:
// pptx.writeFile({ fileName: path.join(D, 'ad-slaydlar.pptx') }).then(f => console.log('wrote', f));
module.exports = { pptx, C, F, S, base, card, txt, ball, apple, star, balloon, emptySlot, numCircle, numCard, img };
