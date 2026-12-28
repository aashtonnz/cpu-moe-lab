const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const metrics=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390,340]){
   await page.setViewportSize({width,height:1150});
   const n=await page.evaluate(metrics=>{
    const seen=new Set();let count=0;
    const check=x=>{if(!x)throw Error('Mismatch at '+count)};
    for(const opt of el('group').options){
     el('group').value=opt.value;el('group').dispatchEvent(new Event('change'));
     let size=0;
     for(const task of el('task').options){
      el('task').value=task.value;el('task').dispatchEvent(new Event('change'));
      const base=Number(task.value);
      for(const v of [0,1]){
       if(v)el('b').click();size++;
       const i=base+v;
       check(el('note').textContent===metrics.inputs[i].source);
       check(el('request').textContent===metrics.inputs[i].request);
       check(el('note').querySelector('mark'));
       check(el('truth').textContent.includes(metrics.inputs[i].key[0]??'unknown'));
       for(const [z,id] of Object.keys(names).entries()){
        const r=metrics.rows.find(r=>r.i===i&&r.arm===id),card=el('grid').children[z];
        check(card.querySelector('.reply').textContent===r.text);
        check(card.querySelector('p').textContent===r.note);
        check(card.querySelector('span').textContent===(r.passed?'Pass':r.faithful?'Facts only':'Miss'));
        count++;seen.add(id+i);
       }
       document.querySelectorAll('details').forEach(d=>d.open=true);
       check(document.documentElement.scrollWidth<=innerWidth);
      }
     }
     check(size===metrics.groups.Q[opt.value].n);
    }
    el('group').value='all';loadGroup();return {count,unique:seen.size};
   },metrics);
   assert.equal(n.unique,192);console.log(width,n);
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
