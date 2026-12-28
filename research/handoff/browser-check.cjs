const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),issues=[];
  p.on('request',r=>issues.push(r.url()));p.on('pageerror',e=>issues.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const expected=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:980});
   const n=await p.evaluate(exp=>{
    let count=0;
    function check(){if(document.documentElement.scrollWidth>innerWidth)throw Error('width');count++}
    for(const btn of id('tabs').children){
     btn.click();
     const actual=[...id('scores').querySelectorAll('.big')].map(e=>Number(e.textContent));
     const goal=Object.keys(arms).map(a=>exp.groups[btn.value][a].pairs);
     if(JSON.stringify(actual)!==JSON.stringify(goal))throw Error('scores');
     check();
    }
    for(const key of ['pick','trap']){
     const el=id(key);
     for(const opt of el.options){
      el.value=opt.value;el.dispatchEvent(new Event('change'));
      const box=id(key==='pick'?'example':'trial');
      const text=key==='pick'?data.examples[+el.value].text:data.traps[+el.value].changed;
      if(!box.textContent.includes(text)||box.children.length!==2)throw Error('text');
      check()
     }
    }
    id('tabs').firstChild.click();return count
   },expected);
   assert.equal(n,66);console.log(width+'px, '+n+' displays checked');
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
