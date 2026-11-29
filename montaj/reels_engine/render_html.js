const {chromium}=require('playwright');const fs=require('fs');
const items=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const F=process.argv[3];
const ff=(fam,file)=>`@font-face{font-family:${fam};src:url(data:font/ttf;base64,${fs.readFileSync(F+'/'+file+'.ttf').toString('base64')}) format('truetype')}`;
const FONTS=ff('MontBold','MontBold')+ff('MontXBold','MontXBold')+ff('MontSemi','MontSemi')+ff('LoraBd','LoraBd')+ff('LoraIt','LoraIt')+ff('LoraBdIt','LoraBdIt')+ff('CaveatBd','CaveatBd');
(async()=>{const b=await chromium.launch();const ctx=await b.newContext({viewport:{width:1080,height:1920},deviceScaleFactor:0.4});const pg=await ctx.newPage();fs.mkdirSync('cr',{recursive:true});
for(const it of items){
 await pg.setContent(`<style>${FONTS} html,body{margin:0;background:#000} #p{position:relative;width:1080px;height:1920px;overflow:hidden} .fr{position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover}
 .m{color:#F4D77A} ${it.css||''}</style><div id=p>${it.html}</div>`,{waitUntil:'load'});
 await pg.evaluate(()=>document.fonts.ready);
 const el=await pg.$('#p');await el.screenshot({path:'cr/'+it.id+'.png'});}
await b.close();})();
