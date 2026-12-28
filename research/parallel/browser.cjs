const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));
  page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const results=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await page.setViewportSize({width,height:1040});
   const n=await page.evaluate(results=>{
    let count=0,steps=0;
    function check(x){if(!x)throw Error('Mismatch at '+count+' / '+steps)}
    for(const button of el('groups').children){
     button.click();const g=button.dataset.group;
     check(el('pick').options.length===results.groups[g].S.n);
     for(const opt of el('pick').options){
      el('pick').value=opt.value;el('pick').dispatchEvent(new Event('change'));
      const record=results.details[+opt.value];
      check(el('task').textContent===record.task);
      check(el('reply').textContent===record.methods.S.text);
      check(el('reply').querySelectorAll('mark').length===record.methods.L.accepted.length);
      const slider=el('step');
      for(let j=0;j<=+slider.max;j++){
       slider.value=j;slider.dispatchEvent(new Event('input'));
       const [b,offers,h]=data.cases[+opt.value].steps[j];
       check(el('guess').querySelectorAll('.good').length===h);
       check(el('guess').querySelectorAll('.bad').length===Number(h<offers.length));
       check(el('reply').children[b].className==='active');
       check(el('prev').disabled===!j && el('next').disabled===(j===+slider.max));
       if(j===0||j===+slider.max)check(document.documentElement.scrollWidth<=innerWidth);
       steps++;
      }
      el('prev').click();check(+slider.value===+slider.max-1);el('next').click();check(+slider.value===+slider.max);count++;
     }
    }
    group('all');return {count,steps};
   },results);
   assert.deepEqual(n,{count:30,steps:2072});console.log(width,n);
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
