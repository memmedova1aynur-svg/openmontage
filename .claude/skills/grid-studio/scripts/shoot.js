// node shoot.js <html> <outDir>: hər .post üçün mətnli və mətnsiz kadr + mətn qutuları
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{const [,,html,out]=process.argv,b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:+(process.env.SCALE||1)});
await p.goto('file://'+path.resolve(html));await p.evaluate(()=>document.fonts.ready);
await p.evaluate(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>{throw Error('şəkil açılmadı: '+i.src)}))));
const n=await p.locator('.post').count(),info=[];
for(let i=0;i<n;i++){const el=p.locator('.post').nth(i);
 info.push(await el.evaluate(e=>{const o=e.getBoundingClientRect();return{id:e.id,face:e.dataset.face?JSON.parse(e.dataset.face):null,texts:[...e.querySelectorAll('.t')].map(t=>{const r=document.createRange();r.selectNodeContents(t);
  const L=[...r.getClientRects()].filter(q=>q.width>1).map(q=>[q.left-o.left,q.top-o.top,q.right-o.left,q.bottom-o.top]);const c=getComputedStyle(t);
  return{text:t.innerText,hand:t.classList.contains('hand'),lines:L,size:parseFloat(c.fontSize),lh:parseFloat(c.lineHeight),color:c.color,bg:(x=>x?getComputedStyle(x).backgroundColor:c.backgroundColor)(t.querySelector(':scope>span[style^=background]'))}})}}));
 await el.screenshot({path:path.join(out,info[i].id+'.png')});
 await el.evaluate(e=>e.classList.add('nt'));await el.screenshot({path:path.join(out,'.'+info[i].id+'_bg.png')});await el.evaluate(e=>e.classList.remove('nt'))}
fs.writeFileSync(path.join(out,'.info.json'),JSON.stringify(info));await b.close()})().catch(e=>{console.error(e.message);process.exit(1)})
