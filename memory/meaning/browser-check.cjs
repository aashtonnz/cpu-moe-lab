const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(4000);
  await p.setContent(fs.readFileSync(process.argv[2]||'Meaning-comparison.html','utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:930});
   await p.click('#second');
   assert.match(await p.locator('#grid').innerText(),/hoping.*plan/);
   if(process.env.SHOTS)await p.screenshot({path:process.env.SHOTS+width+'.png',fullPage:true});
   for(const test of ['first','second']){
    await p.click('#'+test);
    const count=await p.locator('option').count();
    assert.equal(count,test==='first'?9:5);
    for(let i=0;i<count;i++){
     await p.selectOption('#method',{index:i});
     await p.evaluate(()=>{
      for(let j=0;j<24;j++){
       document.querySelectorAll('#groups button')[j].click();
       if(document.querySelectorAll('.panel').length!==4||document.body.innerText.includes('undefined'))throw Error('Missing results')
       if(document.documentElement.scrollWidth>innerWidth)throw Error('Overflow')
      }
     })
    }
   }
  }
  assert.deepEqual(errors,[]);
  console.log('All 14 method views, 24 groups each, desktop and mobile widths passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
