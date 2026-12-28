const fs = require('node:fs');
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(), errors=[];
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',req=>errors.push(req.url()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const raw=fs.readFileSync(process.argv[3],'utf8').trim().split('\n').map(s=>JSON.parse(s));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:900});
   await p.selectOption('#subject','double-06');
   await p.click('button[data-k="64"]');
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   const observed=await p.evaluate(()=>{
    const results=[];
    for(const opt of Array.from($('subject').options)){
     $('subject').value=opt.value;
     $('subject').onchange();
     for(const button of document.querySelectorAll('button')){
      button.click();
      if(document.documentElement.scrollWidth>innerWidth)throw Error('Overflow');
      const cards=Array.from(document.querySelectorAll('article'));
      results.push(cards.map(c=>['good','wrong','unknown','blocked'].map(k=>c.querySelectorAll('.cell.'+k).length)));
     }
    }
    return results;
   });
   const expected=raw.flatMap(r=>['prefix','32','48','64'].map(k=>['one','many','simple'].map(m=>{
    const x=r.methods[m].points[k];
    return [x.tp+x.tn,x.fp+x.fn,x.unknown,x.blocked];
   })));
   assert.equal(observed.length,240);
   assert.deepEqual(observed,expected);
   await p.locator('.cell').first().click();
   assert.match(await p.textContent('#detail'),/Pair 1 → 2/);
  }
  assert.deepEqual(errors,[]);
  console.log('All 60 cases × 4 budgets × 3 methods agree with raw results at 2 widths. No network requests.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
