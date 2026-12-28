const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));
  page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const results=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  const limits=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
  for(const width of [1180,390]){
   await page.setViewportSize({width,height:1040});
   const n=await page.evaluate(({results,limits})=>{
    let n=0;
    function check(){if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow');n++}
    for(const button of el('groups').children){
     button.click();const k=button.value;
     const stats=results.groups[k];
     for(const [index,m] of Object.keys(methods).entries()){
      const txt=el('cards').children[index].textContent;
      if(!txt.includes(stats[m].seconds.toFixed(1)+' seconds')||!txt.includes(stats[m].accepted+' / '+stats[m].n))throw Error('counts')
     }
     check();
     for(const cost of el('rule').options){
      el('rule').value=cost.value;el('rule').dispatchEvent(new Event('change'));
      for(const valid of [true,false]){
       el('valid').checked=valid;el('valid').dispatchEvent(new Event('change'));
       const expected=limits[k][valid?'accepted':'all'];
       if(expected.visible&&!el('ideal').textContent.includes('at least '+expected[cost.value]+' choices'))throw Error('limits');
       check()
      }
     }
     for(const option of el('pair').options){
      el('pair').value=option.value;el('pair').dispatchEvent(new Event('change'));
      for(const name of ['a','b']){
       el(name).click();
       const r=d.rows[+option.value+Number(name==='b')];
       if(el('question').textContent!==r.question||!r.notes.every(t=>el('notes').textContent.includes(t)))throw Error('input');
       for(const codes of [true,false]){
        el('codes').checked=codes;el('codes').dispatchEvent(new Event('change'));
        for(const [i,m] of Object.keys(methods).entries()){
         const a=r.results[m],box=el('answers').children[i];
         if(!box.querySelector('.reply').textContent.includes(a.text))throw Error('reply');
         if(codes!==!!box.querySelector('.raw')||(codes&&!box.querySelector('.raw').textContent.includes(a.raw)))throw Error('codes');
        }
        check()
       }
      }
     }
    }
    show('all');return n
   },{results,limits});
   assert.equal(n,132);console.log(width+'px, '+n+' states verified');
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
