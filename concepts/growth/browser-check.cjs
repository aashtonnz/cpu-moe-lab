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
   await p.reload();
   await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   const check=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&
    log.length===new Set(log.map(r=>r[0])).size&&events.every(e=>count(e.x^e.a)===1&&target[e.x]!==target[e.a])&&
    range.every(x=>{let rows=log.filter(([a])=>!((a^x)&found));return predict(x)===(!rows.length||rows.some(r=>r[1]!==rows[0][1])?2:+rows[0][1])})));
   await check();
   await p.click('#reset');assert(await p.evaluate(()=>!log.length&&map.root===2));
   for(let i=0;i<4;i++){
    await p.selectOption('#preset',{index:i});
    for(let j=0;j<16;j++){await p.click('#step');await check()}
    assert(await p.evaluate(()=>range.every(x=>predict(x)===+target[x])));
    assert(await p.isDisabled('#all'));
    await p.click('#undo');assert(await p.evaluate(()=>log.length===15));
   }
   await p.locator('#grid button').first().click();assert(await p.evaluate(()=>!log.length&&target[0]));
   await p.click('#all');await check();
   assert(await p.evaluate(()=>{
    for(let v=0;v<128;v++){
     const t=[0,65535,42405,4244][v]??((v*31217)%65536);
     target=range.map(x=>!!(t>>x&1));log=[];train();
     for(let j=0;j<16;j++)ask();
     if(!range.every(x=>predict(x)===+target[x]))return false
    }
    return true
   }));
   console.log(width,'px, four presets at every step, custom edit, restart, undo and 128 extra rules passed');
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
