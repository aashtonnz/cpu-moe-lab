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
    let layers=0,tokens=0,policies=0;
    function check(x){if(!x)throw Error('Mismatch at '+[layers,tokens,policies].join('/'))}
    for(const button of el('group').children){
     button.click();const d=metrics.groups[button.dataset.g];
     check(el('case').options.length===d.n);
     for(let k=1;k<=36;k++){
      el('depth').value=k;el('depth').dispatchEvent(new Event('input'));
      check(el('detail').textContent.startsWith(d.layers[k-1].agree+' of '+d.steps+' '));
      check(el('chart').querySelectorAll('polyline').length===2);layers++;
     }
     for(const opt of el('case').options){
      el('case').value=opt.value;el('case').dispatchEvent(new Event('change'));
      const r=metrics.details[Number(opt.value)];
      check(el('question').textContent===r.q&&el('full').textContent===r.full&&el('cut').textContent===r.shallow);
      for(const btn of el('tokens').children){
       btn.click();
       check(btn.getAttribute('aria-pressed')==='true');
       check(el('track').children.length===36&&el('track').lastChild.className==='hit');
       tokens++;
      }
      check(document.documentElement.scrollWidth<=innerWidth);
     }
    }
    for(const op of el('policy').options){
     el('policy').value=op.value;el('policy').dispatchEvent(new Event('change'));
     check(el('gate').textContent.includes(metrics.policies[Number(op.value)].errors+' of '+metrics.groups.all.steps));
     check(document.documentElement.scrollWidth<=innerWidth);policies++;
    }
    el('depth').value=24;group('all');return {layers,tokens,policies};
   },metrics);
   assert.deepEqual(n,{layers:144,tokens:metrics.groups.all.steps*2,policies:17});
   console.log(width,n);
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
