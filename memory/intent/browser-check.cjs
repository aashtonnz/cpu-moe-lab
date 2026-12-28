const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),errors=[];
  p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(4000);
  await p.setContent(fs.readFileSync(process.argv[2]||'Intent-lab.html','utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:900});await p.click('#second');
   if(process.env.SHOTS)await p.screenshot({path:process.env.SHOTS+width+'.png',fullPage:true});
   for(const [n,field] of ['confirmed','pending','hypothetical'].entries()){
    await p.locator('#intents button').nth(n).click();
    assert.match(await p.locator('#'+field).textContent(),/12:19/);
    if(n)assert.match(await p.locator('#confirmed').textContent(),/17:44/);
   }
   for(const test of ['first','second']){
    await p.click('#'+test);
    assert.equal(await p.locator('#reader option').count(),test==='first'?6:14);
    await p.evaluate(()=>{
     for(const option of el('reader').options){
      el('reader').value=option.value;
      for(let i=1;i<=24;i++){
       group=i;
       for(const [mode,retain] of [['fact',false],['fact',true],['request',false],['request',true],
                                 ['possible',false],['possible',true],['clarify',false]]){
        kind=mode;keep=retain;render();
        if(!el('quote').textContent||document.body.textContent.slice(0,1000).includes('undefined'))throw Error('Missing content')
       }
      }
     }
    });
    for(let i=1;i<=24;i++){
     await p.selectOption('#meeting',String(i));
     assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width)
    }
   }
  }
  assert.deepEqual(errors,[]);console.log('Verified 3,360 stored cases at two widths and the three state transitions.')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
