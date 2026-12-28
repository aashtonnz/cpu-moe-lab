const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await b.newPage(),errors=[];
  p.on('request',r=>errors.push(r.url()));p.on('pageerror',e=>errors.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const scores=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390,340]){
   await p.setViewportSize({width,height:1480});
   const size=await p.evaluate(metrics=>{
    let seen=0;
    function check(v,msg){if(!v)throw Error(msg+' '+seen)}
    for(const opt of el('task').options)for(const btn of el('method').options){
     el('task').value=opt.value;el('method').value=btn.value;el('method').dispatchEvent(new Event('change'));
     const r=metrics.rows.find(v=>v.i===+opt.value&&v.m===btn.value);
     check(el('answer').textContent===r.text,'reply');
     check(el('grade').textContent.startsWith(r.accepted?'Passed':'Failed'),'score');
     check(el('why').textContent===r.why,'review');
     check(+el('sent').textContent===r.native&&+el('waiting').textContent===0,'finish');
     for(const t of [0,2500,5000,7500,10000]){
      el('slider').value=t;el('slider').dispatchEvent(new Event('input'));
      const e=row.timeline.filter(v=>v[0]<=t/10000*r.end_ms).at(-1)||[0,0,0,0];
      check(+el('made').textContent===e[1]&&+el('sent').textContent===e[2]&&+el('waiting').textContent===e[1]-e[2],'queue');
      check(document.documentElement.scrollWidth<=innerWidth,'width');
      if(e[3])check(el('answer').textContent===[...r.text].slice(0,e[3]).join(''),'partial reply')
     }
     seen++
    }
    el('task').value='0';el('method').value='batch';render();
    el('play').click();check(el('play').textContent==='Pause','playing');el('play').click();
    check(el('play').textContent==='Replay','paused');render();return seen
   },scores);
   assert.equal(size,24);console.log(width,size);
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
