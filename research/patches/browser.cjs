const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await b.newPage(),errors=[];
  p.on('request',r=>errors.push(r.url()));p.on('pageerror',e=>errors.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const results=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390,340]){
   await p.setViewportSize({width,height:1520});
   const count=await p.evaluate(metrics=>{
    const seen=new Set();
    function check(v,msg){if(!v)throw Error(msg+' at '+seen.size)}
    for(const key of ['local','decision','fresh','all']){
     el('group').value=key;el('group').dispatchEvent(new Event('change'));
     check(el('task').options.length===metrics.groups.copy[key].n,'group');
     for(const opt of el('task').options){
      const i=+opt.value;
      el('task').value=opt.value;el('task').dispatchEvent(new Event('change'));
      for(const btn of el('tabs').children){
       btn.click();const m=btn.value,expected=metrics.rows.find(r=>r.i===i&&r.m===m);
       check(el('badge').textContent===(expected.accepted?'Accepted':'Miss'),'grade');
       check(el('why').textContent===expected.why,'review');
       check(el('program').textContent===(expected.script||''),'script');
       for(const k of [0,5000,10000]){
        el('progress').value=k;el('progress').dispatchEvent(new Event('input'));
        const event=row.events.filter(e=>e[1]<=k/10000*row.end_ms).at(-1);
        const part=expected.text.slice(0,event?event[0]:0);
        if(part)check(el('reply').textContent===part,'partial reply');
        else check(!!el('reply').querySelector('small'),'empty');
        check(document.documentElement.scrollWidth<=innerWidth,'width');
       }
       check(el('reply').querySelectorAll('mark').length===expected.overlap['4'],'matches');
       el('mark').click();check(!el('reply').querySelector('mark'),'toggle');el('mark').click();
       seen.add([i,m].join('.'))
      }
     }
    }
    el('task').value='0';el('task').dispatchEvent(new Event('change'));el('tabs').children[1].click();
    el('play').click();check(el('play').textContent==='Pause','playing');
    el('play').click();check(el('play').textContent==='Replay','cancel');render();return seen.size
   },results);
   assert.equal(count,40);console.log(width,count);
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
