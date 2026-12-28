const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await b.newPage(),errors=[];
  p.on('request',r=>errors.push(r.url()));p.on('pageerror',e=>errors.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const results=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390,340]){
   await p.setViewportSize({width,height:1400});
   const count=await p.evaluate(metrics=>{
    const seen=new Set();
    function check(v,msg){if(!v)throw Error(msg)}
    for(const s of ['fit','test'])for(const k of ['prefix','feedback']){
     el('mode').value=k;el('source').value=s;el('mode').dispatchEvent(new Event('change'));
     for(let i=0;i<15;i++){
      el('plot').children[i].click();
      check(el('readout').textContent.startsWith('Position '+(i+1)+' ·'),'position');
      for(const bar of el('plot').children[i].children)check(parseFloat(bar.style.height)<=100,'scale');
      check(document.documentElement.scrollWidth<=innerWidth,'plot width');
     }
    }
    for(let i=7;i>=0;i--)for(const opt of el('method').options){
     el('method').value=opt.value;el('case').value=i;el('case').dispatchEvent(new Event('change'));
     for(const [j,m] of ['direct',opt.value].entries()){
      const a=el('answers').children[j],r=metrics.rows.find(z=>z.i===i&&z.m===m);
      check(a.querySelector('.quote').textContent===r.text,'reply');
      check(a.querySelector('strong').textContent.startsWith(r.accepted?'Passed':'Failed'),'grade');
      check(a.querySelector('p').textContent===r.why,'explanation');
      check(document.documentElement.scrollWidth<=innerWidth,'text width');
      seen.add(i+'.'+m)
     }
    }
    el('method').value='guided';pos=8;draw();show();return seen.size
   },results);
   assert.equal(count,40);console.log(width,count);
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
