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
    for(const b of el('tabs').querySelectorAll('button')){
     b.click();
     check(el('tabs').querySelector('[aria-pressed=true]')===b,'chart selection');
     const bars=Array.from(el('bars').querySelectorAll('b'));
     check(bars.length===5,'bars');
     ['fixed','prompt','previous','aligned','current'].forEach((k,j)=>{
       check(bars[j].textContent===(100*data.energy[b.value][k]).toFixed(1)+'%','fraction')
     });
    }
    for(const opt of el('task').options)for(const btn of el('method').options){
     el('task').value=opt.value;el('method').value=btn.value;el('method').dispatchEvent(new Event('change'));
     const r=metrics.rows.find(v=>v.i===+opt.value&&v.m===btn.value);
     check(el('reply').textContent===(r.text||'No text delivered.'),'reply');
     check(el('question').textContent.includes(data.tasks[Math.floor(r.i/2)].versions[r.i%2]),'variant');
     check(el('result').textContent.startsWith(r.accepted?'Passed':'Failed'),'score');
     check(el('reason').textContent===r.why,'review');
     check(document.documentElement.scrollWidth<=innerWidth,'width');
     seen++
    }
    el('task').value='12';el('method').value='p25';chart(25);show();return seen
   },scores);
   assert.equal(size,128);console.log(width,size);
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
