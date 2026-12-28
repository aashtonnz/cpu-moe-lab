const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const metrics=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await page.setViewportSize({width,height:1100});
   const n=await page.evaluate(metrics=>{
    let checked=0;
    const check=x=>{if(!x)throw Error('Mismatch at '+checked)};
    for(let i=0;i<12;i++)for(let j=0;j<2;j++){
     el('task').value=Math.floor(i/2);el('task').dispatchEvent(new Event('change'));
     el('history').children[j].click();el('variant').children[i%2].click();
     check(el('bulletin').hidden===!j);
     el('bulletin').open=true;
     check(el('grid').children.length===3-j);
     for(const [z,m] of [...(j?'rq':'rqb')].entries()){
      const r=metrics.rows.find(x=>x.i===i&&x.long===j&&x.model===m);
      const card=el('grid').children[z];
      check(card.querySelector('.output').textContent===r.text);
      check(card.querySelector('p').textContent===r.note);
      check(card.querySelector('span').textContent===({ok:'Pass',stale:'Stale',fail:'Miss'})[r.grade]);
      checked++;
     }
     check(document.documentElement.scrollWidth<=innerWidth);el('bulletin').open=false;
    }
    return checked;
   },metrics);
   assert.equal(n,60);console.log(width,n,'outputs checked');
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
