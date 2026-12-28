const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),issues=[];
  p.on('request',r=>issues.push(r.url()));
  p.on('pageerror',e=>issues.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const expected=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:990});
   const n=await p.evaluate(exp=>{
    let count=0;
    function check(){
     if(document.documentElement.scrollWidth>innerWidth)throw Error('width');
     count++
    }
    for(const btn of el('groups').children){
     btn.click();
     for(const state of [true,false]){
      el('mix').checked=state;
      el('mix').dispatchEvent(new Event('change'));
      const keys=state?Object.keys(names):d.arms;
      const rows=[...el('bars').querySelectorAll('.row')];
      if(rows.length!==keys.length)throw Error('arms');
      rows.forEach((r,i)=>{
       const expected=exp.groups[btn.value][keys[i]];
       const scores=r.querySelectorAll('.big');
       if(+scores[0].textContent!==expected.pairs||scores[1].textContent!==fmt(expected.seconds))throw Error('totals')
      });
      check()
     }
     for(const setting of ['0','2']){
      el('budget').value=setting;el('budget').dispatchEvent(new Event('change'));
      const pick=el('pair');
      for(let i=0;i<pick.options.length;i++){
       const ex=d.examples[+pick.value];
       const block=el('examples');
       if(block.children.length!==2||!block.textContent.includes(ex.items[1].text))throw Error('example');
       if(btn.value==='fallback'&&ex.group==='operation')throw Error('fallback');
       for(const [j,item] of ex.items.entries()){
        if(!block.children[j].textContent.includes(item.key))throw Error('reference');
        if(!block.children[j].textContent.includes(item.answers[+setting].response))throw Error('output');
        if(item.shadow.length&&!block.children[j].textContent.includes(item.shadow[+setting+1].response))throw Error('shadow')
       }
       check();el('next').click();
      }
     }
    }
    for(const a of d.arms){
     el('method').value=a;el('method').dispatchEvent(new Event('change'));
     if(!el('detail').textContent.includes(exp.groups.fallback[a].ok+' right'))throw Error('details');
     for(const speed of [1,2,4,0]){
      el('speed').value=String(speed);el('speed').dispatchEvent(new Event('change'));
      const results=exp.groups.fallback[a],after=d.timing[a].after_first_seconds;
      const seconds=results.seconds-after+(speed===0?0:after/speed);
      if(!el('estimate').textContent.includes((results.ok*60/seconds).toFixed(1)+' correct'))throw Error('estimate');
      check()
     }
    }
    el('groups').firstChild.click();return count
   },expected);
   assert.equal(n,220);console.log(width+'px, '+n+' views checked');
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
