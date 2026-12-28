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
       const i=base+v,c=metrics.inputs[i];
       check(el('request').textContent===c.request);
       check(el('truth').textContent.includes(c.key[0]??'unknown'));
       for(const [z,id] of Object.keys(names).entries()){
        const r=metrics.rows.find(r=>r.i===i&&r.m===id),card=el('grid').children[z];
        check(card.querySelector('.reply').textContent===r.text);
        check(card.querySelector('p').textContent===r.note);
        check(card.querySelector('span').textContent===(r.passed?'Pass':r.faithful?'Facts only':'Miss'));
        if(r.reverse){
         el('focus').value=id;el('focus').dispatchEvent(new Event('change'));
         check(el('note').textContent===c.source);
         check(el('reversed').textContent.includes(values(r.reverse)));
         for(let k=0;k<2;k++){
          const selector=k===0?'mark.first, mark.both':'mark.second, mark.both';
          check(Array.from(el('note').querySelectorAll(selector),n=>n.textContent).join('')===(r.values[k]??''));
         }
         check(document.documentElement.scrollWidth<=innerWidth);
        }
        count++;seen.add(id+i);
       }
      }
     }
     check(size===metrics.groups.joint[opt.value].n);
    }
    el('group').value='all';el('focus').value='joint';loadGroup();return {count,unique:seen.size};
   },metrics);
   assert.equal(n.unique,160);console.log(width,n);
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
