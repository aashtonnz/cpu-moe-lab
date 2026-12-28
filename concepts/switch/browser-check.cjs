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
   await p.evaluate(()=>{$('rule').selectedIndex=0;$('reset').click();test(1);test(2);$('group').value='novel';$('budget').value='48';$('run').value='branch';table()});
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   assert(await p.evaluate(()=>!state.reject&&log.length===2));
   await p.click('#ask');assert(await p.evaluate(()=>state.reject&&log.length===3));
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'b.png',fullPage:true});
   await p.click('#undo');assert(await p.evaluate(()=>!state.reject&&log.length===2));
   await p.click('#reset');assert(await p.evaluate(()=>log.length===0));
   for(let i=0;i<5;i++){
    await p.selectOption('#rule',{index:i});
    await p.click('#cards button:nth-child(4)');await p.click('#next');
    assert.equal(await p.evaluate(()=>state.reject),i!==4);
    assert(await p.evaluate(()=>log.length===8&&document.documentElement.scrollWidth<=innerWidth));
   }
   const n=await p.evaluate(()=>{
    let count=0;
    for(const run of ['run','branch'])for(const option of $('group').options)for(const b of $('budget').options){
     $('run').value=run;$('group').value=option.value;$('budget').value=b.value;table();
     const g=results[run][option.value],s=g[b.value],keys=['prior','passive','active','diagram'];
     if(run==='branch')keys.push('continue');
     keys.forEach((k,i)=>{
      const y=s[k],r=$('stats').children[i],actual=[...r.children].slice(1).map(c=>c.textContent);
      const expected=[...y.slice(0,3).map(x=>x.toLocaleString('en-US')),y[4]===null?'—':y[4]+' / '+g.subjects];
      if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error('mismatch '+k)
     });
     if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow');
     count++
    }
    return count
   });
   assert.equal(n,132);
   console.log(width,'px · five lamp rules, undo, reset and',n,'comparisons verified');
  }
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
