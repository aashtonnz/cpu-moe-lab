const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const metrics=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await page.setViewportSize({width,height:1100});
   const n=await page.evaluate(metrics=>{
    let checked=0,points=0;
    const check=x=>{if(!x)throw Error('Mismatch at '+[checked,points])};
    for(let i=0;i<6;i++)for(const v of ['a','b']){
     el('task').value=i;el('task').dispatchEvent(new Event('change'));el(v).click();
     const rows=metrics.rows.filter(r=>r.i===i&&r.v===v);
     check(el('grid').children.length===4);
     el('start').click();
     for(const node of document.querySelectorAll('.reply'))check(node.textContent==='Waiting for text…');
     for(const ms of new Set(rows.flatMap(r=>r.frames.map(f=>f[0])))){
      el('clock').value=ms;el('clock').dispatchEvent(new Event('input'));
      for(const [z,r] of rows.entries()){
       const frame=r.frames.filter(f=>f[0]<=ms).at(-1);
       const actual=el('grid').children[z];
       check(actual.querySelector('small').textContent.includes('· '+(frame?frame[1]:0)+' ready'));
       const text=actual.querySelector('.reply').textContent;
       check(text==='Waiting for text…'||text==='[empty reply]'||r.text.startsWith(text));points++;
      }
     }
     el('finish').click();
     for(const [z,r] of rows.entries()){
      const card=el('grid').children[z];
      check(card.querySelector('.reply').textContent===(r.text||'[empty reply]'));
      check(card.querySelector('p').textContent===r.note);
      check(card.querySelector('span').textContent===(r.grade==='ok'?'Pass':'Miss'));
      checked++;
     }
     check(document.documentElement.scrollWidth<=innerWidth);
    }
    return {checked,points};
   },metrics);
   assert.equal(n.checked,48);console.log(width,n);
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
