// node cards_render.js <spec.json> <outdir>  — video qrafika kartları (1080x1920). Mətn yalnız spec-dən (danışılandan).
const fs = require('fs'), path = require('path');
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = process.argv[3]; fs.mkdirSync(out, { recursive: true });
const F = '/home/user/openmontage/.claude/skills/ig-carousel/fonts/';
const b64 = w => 'data:font/ttf;base64,' + fs.readFileSync(F + 'Montserrat-' + w + '.ttf').toString('base64');
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const css = `
@font-face{font-family:M;font-weight:500;src:url(${b64('500')})}
@font-face{font-family:M;font-weight:700;src:url(${b64('700')})}
@font-face{font-family:M;font-weight:800;src:url(${b64('800')})}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;background:#013A3C;color:#F6F9F7;font-family:M,sans-serif;position:relative;overflow:hidden}
.top{position:absolute;left:80px;right:80px;top:110px;display:flex;align-items:center;gap:26px;font-size:26px;font-weight:700;letter-spacing:.22em;color:#E3B130}
.top i{flex:1;height:2px;background:#E3B130;opacity:.8}
.ring{position:absolute;left:54px;top:1486px;width:312px;height:312px;border-radius:50%;background:#E3B130}
h1{position:absolute;left:80px;right:80px;top:230px;font-size:76px;line-height:1.12;font-weight:800}
.row{position:absolute;left:80px;right:80px;display:flex;align-items:center;gap:36px;font-size:56px;font-weight:700;line-height:1.15;padding-bottom:34px;border-bottom:2px solid rgba(246,249,247,.22)}
.row .n{flex:none;width:92px;height:92px;border-radius:50%;background:#E3B130;color:#013A3C;font-weight:800;font-size:46px;display:flex;align-items:center;justify-content:center}
.big{position:absolute;left:0;right:0;top:300px;text-align:center;font-size:560px;font-weight:800;line-height:1;color:#E3B130}
.cap1{position:absolute;left:0;right:0;top:900px;text-align:center;font-size:84px;font-weight:800}
.cap2{position:absolute;left:0;right:0;top:1030px;text-align:center;font-size:48px;font-weight:500;color:#D6EBE6}
`;
(async () => {
  const br = await chromium.launch(); const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const c of spec.cards) {
    if (c.kind === 'pill') {
      const top = c.pos === 'bottom' ? 1640 : 250;
      await pg.setContent(`<html><head><meta charset="utf-8"><style>${css}body{background:transparent!important}.pill{position:absolute;left:0;right:0;top:${top}px;display:flex;justify-content:center}.pill span{background:#E3B130;color:#013A3C;font-weight:800;font-size:50px;letter-spacing:.03em;white-space:nowrap;padding:20px 44px;border-radius:60px;box-shadow:0 8px 24px rgba(0,0,0,.35)}</style></head><body><div class="pill"><span>${esc(c.text)}</span></div></body></html>`);
      await pg.evaluate(() => document.fonts.ready);
      await pg.screenshot({ path: path.join(out, c.file), omitBackground: true });
      continue;
    }
    let body = `<div class="top">${esc(c.tag || '')}<i></i></div><div class="ring"></div>`;
    if (c.kind === 'stat') {
      body += `<div class="big">${esc(c.value)}</div><div class="cap1">${esc(c.label)}</div><div class="cap2">${esc(c.sub || '')}</div>`;
    } else {
      body += `<h1>${esc(c.title)}</h1>`;
      c.items.slice(0, c.show).forEach((t, i) => {
        body += `<div class="row" style="top:${520 + i * 215}px"><span class="n">${i + 1}</span><span>${esc(t)}</span></div>`;
      });
    }
    await pg.setContent(`<html><head><meta charset="utf-8"><style>${css}</style></head><body>${body}</body></html>`);
    await pg.evaluate(() => document.fonts.ready);
    await pg.screenshot({ path: path.join(out, c.file) });
  }
  await br.close();
})();
