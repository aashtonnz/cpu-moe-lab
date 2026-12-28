const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const metrics=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390,340]){
   await page.setViewportSize({width,height:1100});
   const n=await page.evaluate(metrics=>{
    const seen=new Set();
    let count=0;
    const check=x=>{if(!x)throw Error('Mismatch at '+count)};
    for(const [i,g] of Object.values(metrics.groups).entries()){
     const line=el('summary').children[i+1];
     check(line.lastChild.textContent===g.accepted+'/6');
     check(line.children[2].textContent===g.median_raw.toFixed(1));
    }
    for(let i=0;i<6;i++)for(const m of ['s','l']){
     el('task').value=Math.floor(i/2);el('task').dispatchEvent(new Event('change'));
     el(i%2?'b':'a').click();el(m).click();
     for(const detail of document.querySelectorAll('details'))detail.open=true;
     check(el('grid').children.length===4);
     for(const [z,id] of [m,m+'+given',m+'+live','q'].entries()){
      const r=metrics.rows.find(r=>r.i===i&&r.method===id);
      const card=el('grid').children[z];
      check(card.querySelector('.reply').textContent===(r.text||'[empty]'));
      check(card.querySelector('p').textContent===r.reason);
      check(card.querySelector('span').textContent===(r.full?'Pass':'Miss'));
      if(r.plan)check(el('plan').textContent===(r.plan.text||'[empty]'));
      count++;seen.add(id+i);
     }
     check(document.documentElement.scrollWidth<=innerWidth);
    }
    return {count,unique:seen.size};
   },metrics);
   assert.equal(n.unique,42);console.log(width,n);
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
