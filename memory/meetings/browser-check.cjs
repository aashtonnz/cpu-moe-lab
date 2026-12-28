const {chromium}=require('playwright'),assert=require('assert/strict');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
 const p=await b.newPage(),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.setContent(require('fs').readFileSync(process.argv[2]||'Calendar-comparison.html','utf8'));p.setDefaultTimeout(3000);
 for(const width of [1190,390]){
  await p.setViewportSize({width,height:920});await p.click('#second');
  for(const test of ['first','second']){
   await p.click('#'+test);
   assert.equal(await p.locator('select').first().locator('option').count(),test==='first'?20:10);
   for(const control of ['main','control']){
    await p.click('#'+control);await p.click('#prev');await p.click('#next');
    const number=control==='main'?20:12;
    assert.equal(await p.locator('#pairs button').count(),number);
    await p.evaluate(()=>{for(let i=0;i<document.querySelectorAll('#pairs button').length;i++){
     document.querySelectorAll('#pairs button')[i].click();
     if(document.querySelectorAll('#cases .case').length!==2)throw Error('missing cases')
    }});
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
    await p.locator('select').first().selectOption({index:1})
   }
   assert.ok(!(await p.locator('body').innerText()).includes('undefined'));
   assert.ok(!(await p.locator('select').first().textContent()).includes('undefined'))
  }
 }
 assert.deepEqual(errors,[]);console.log('Verified every pair and both layouts')
 }finally{await b.close()}
})().catch(e=>{console.log(e);process.exitCode=1})
