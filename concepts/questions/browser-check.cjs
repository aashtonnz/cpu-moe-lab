const fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),errors=[];
  p.on('pageerror',e=>errors.push(String(e)));p.on('request',r=>errors.push(r.url()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const data=JSON.parse(fs.readFileSync(process.argv[3],'utf8')).probe;
  assert.deepEqual(await p.evaluate(()=>data),data);
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:960});
   await p.click('#reset');
   await p.selectOption('#group','boundary');
   await p.getByRole('button',{name:'32',exact:true}).click();
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   await p.click('#switches button:first-child');assert(await p.evaluate(()=>mask===14));
   await p.click('#suggest');assert(await p.evaluate(()=>live.filter(p=>hit(mask,p)).length===15));
   await p.click('#ask');await p.click('#undo');
   assert(await p.evaluate(()=>live.length===28&&!historyLog.length));
   const old=await p.evaluate(()=>secret);
   await p.click('#new');assert.notEqual(await p.evaluate(()=>secret),old);
   const counts=await p.evaluate(()=>pairs.map(pair=>{
    secret=pair;$('reset').click();
    while(live.length>1){
     $('suggest').click();
     let before=live.length;
     $('ask').click();
     if(live.length>=before||!live.includes(pair)||document.documentElement.scrollWidth>innerWidth)throw Error('bad transition');
    }
    if(!$('ask').disabled||live[0]!==pair)throw Error('wrong pair');
    return historyLog.length
   }));
   for(const [key,group] of Object.entries(data)){
    await p.selectOption('#group',key);
    for(const n of [0,8,16,24,32,48]){
     await p.getByRole('button',{name:String(n),exact:true}).click();
     const matrix=await p.locator('#stats tr').evaluateAll(rows=>rows.map(row=>[...row.children].slice(1).map(c=>c.textContent)));
     assert.deepEqual(matrix,['combined','checked','lottery_checked'].map(m=>{
      const s=group[n][m];return [...s.slice(0,3).map(x=>x.toLocaleString('en-US')),s[4]?s[3]+' / '+s[4]:'—']
     }));
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
   }
   console.log(width,'px, 28 pairs solved in',Math.min(...counts),'to',Math.max(...counts),'tests. All 36 comparisons match.');
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
