const {chromium}=require('playwright');const fs=require('fs');
const items=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const F=process.argv[3];
const ff=(fam,file)=>`@font-face{font-family:${fam};src:url(data:font/ttf;base64,${fs.readFileSync(F+'/'+file+'.ttf').toString('base64')}) format('truetype')}`;
const FONTS=ff('MontBold','MontBold')+ff('MontXBold','MontXBold')+ff('MontSemi','MontSemi')+ff('LoraBd','LoraBd')+ff('LoraIt','LoraIt')+ff('LoraBdIt','LoraBdIt')+ff('CaveatBd','CaveatBd');
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:1080,height:900}});fs.mkdirSync('gen',{recursive:true});
for(const it of items){
 await pg.setContent(`<style>${FONTS} body{margin:0;background:transparent} #wrap{display:inline-block;padding:${it.pad||'40px'}} ${it.css}</style><div id=wrap>${it.html}</div>`);
 await pg.evaluate(()=>document.fonts.ready);
 const el=await pg.$('#wrap');await el.screenshot({path:'gen/'+it.id+'.png',omitBackground:true});}
await b.close();})();
