const fs=require('node:fs'), assert=require('node:assert/strict');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(), errors=[];
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',r=>errors.push(r.url()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:1000});
   await p.selectOption('#target','4');
   await p.click('#reset');
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   const results=await p.evaluate(()=>{
    const runs=[];
    for(let target=0;target<12;target++){
     $('target').value=String(target);
     $('target').onchange();
     const original=map;
     $('skip').click();
     if(map===original||active!==4095)throw Error('Decline changed evidence or repeated map');
     $('undo').click();
     if(map!==original)throw Error('Undo failed');
     let turns=0;
     while(!$('ask').disabled&&turns<12){
      if(document.documentElement.scrollWidth>innerWidth)throw Error('Overflow');
      if(counts[active&votes[map]]===0||counts[active&votes[map]]===counts[active])throw Error('Uninformative question');
      $('ask').click();turns++;
     }
     if(active!==1<<target||!$('answer').textContent.includes(label(rules[target])))throw Error('Miss');
     runs.push(turns);
    }
    return runs;
   });
   assert.equal(results.length,12);
   console.log(width,'px',results.join(','));
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
