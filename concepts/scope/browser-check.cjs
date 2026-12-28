const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),errors=[];
  p.on('pageerror',e=>errors.push(String(e)));p.on('request',r=>errors.push(r.url()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const data=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  assert.deepEqual(await p.evaluate(()=>results),data);
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:1000});
   await p.evaluate(()=>{$('lesson').selectedIndex=0;start(true);$('group').value='local';$('budget').value='32';$('run').value='repeat';table()});
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   assert(await p.evaluate(()=>shared.length===1&&log.length===3));
   await p.click('#pass');assert(await p.evaluate(()=>shared.length===0&&log.length===4));
   await p.selectOption('#weather',{index:2});await p.click('#pass');
   assert(await p.evaluate(()=>options[1].length===1&&options[1][0]===2));
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'b.png',fullPage:true});
   await p.click('#undo');assert(await p.evaluate(()=>options[1].length===2&&log.length===4));
   await p.click('#reset');assert(await p.evaluate(()=>log.length===2));
   for(let i=0;i<3;i++){
    await p.selectOption('#lesson',{index:i});
    await p.click('#all');
    assert.deepEqual(await p.evaluate(()=>options),[[[1],[2]],[[1],[1]],[[1],[0]]][i]);
    assert(await p.evaluate(()=>log.length===8&&document.documentElement.scrollWidth<=innerWidth));
   }
   const n=await p.evaluate(()=>{
    let count=0;
    for(const run of ['run','repeat'])for(const option of $('group').options)for(const b of $('budget').options){
     $('run').value=run;$('group').value=option.value;$('budget').value=b.value;table();
     const g=results[run][option.value],s=g[b.value],keys=['previous','paired','repair','diagram'];

     keys.forEach((k,i)=>{
      const y=s[k],r=$('stats').children[i],actual=[...r.children].slice(1).map(c=>c.textContent);
      const expected=[...y.slice(0,3).map(x=>x.toLocaleString('en-US')),y[6]+' / '+g.subjects];
      if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error('mismatch '+k)
     });
     if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow');
     count++
    }
    return count
   });
   assert.equal(n,132);
   console.log(width,'px · three road rules, undo, reset and',n,'comparisons verified');
  }
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
