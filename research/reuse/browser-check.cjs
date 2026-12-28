const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try {
  const p=await browser.newPage(),issues=[];
  p.on('request',r=>issues.push(r.url()));p.on('pageerror',e=>issues.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const data=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:1050});
   const n=await p.evaluate(exp=>{
    let count=0;
    function check(){if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow');count++}
    for(const b of el('scope').children){
     b.click();const stats=b.value==='all'?exp.overall:exp.steps[b.value];
     Object.keys(modes).forEach((m,i)=>{
      const card=el('totals').children[i];
      if(card.querySelector('.big').textContent!==stats[m].seconds.toFixed(2)+' s')throw Error('time');
      if(!card.textContent.includes(stats[m].ok+' / '+stats[m].n+' correct'))throw Error('count')
     });check()
    }
    for(const option of el('name').options){
     el('name').value=option.value;el('name').dispatchEvent(new Event('change'));
     for(const b of el('step').children){
      b.click();const row=d.records.find(r=>r.name===option.value&&r.step===b.value);
      if(!el('expected').textContent.endsWith(row.answer))throw Error('expected');
      if(!el('tokens').textContent.includes(row.arms.reuse.kept+' kept'))throw Error('tokens');
      for(const [i,m] of Object.keys(modes).entries()){
       if(!el('replies').children[i].textContent.includes(row.arms[m].text))throw Error('reply')
      }
      check()
     }
    }
    totals('all');el('name').selectedIndex=0;inspect('change');return count
   },data);
   assert.equal(n,36);console.log(width+'px, '+n+' views checked')
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
