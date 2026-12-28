const fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),errors=[];
  p.on('pageerror',e=>errors.push(String(e)));p.on('request',r=>errors.push(r.url()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:960});
   await p.click('#reset');
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   const n=await p.textContent('#remaining');
   assert(await p.evaluate(()=>rules.length===411&&initial.every(q=>vote(prior,q.x)===q.y)&&!vote(prior,next)&&teacher(next)));
   await p.click('#skip');assert.equal(await p.textContent('#remaining'),n);
   await p.click('#undo');assert.equal(await p.evaluate(()=>next),13);
   const steps=[];
   while(await p.isEnabled('#ask')){
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.click('#ask');steps.push(await p.textContent('#remaining'));assert(steps.length<10);
   }
   assert.equal(await p.textContent('#known'),'64');
   assert(await p.evaluate(()=>active.length===1&&flags.every(x=>vote(active[0],x)===teacher(x))));
   for(let i=0;i<64;i++){
    const square=p.locator('.cell').nth(i);
    await square.evaluate(e=>e.click());
    const label=await p.textContent('#readout');
    assert(label.endsWith((i&3)&&(i&28)!==28?'Water by hand':'Skip'));
   }
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   console.log(width,'px',n,steps.join(','),'64 decisions verified');
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
