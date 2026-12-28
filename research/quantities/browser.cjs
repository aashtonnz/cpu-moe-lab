const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await b.newPage(),errors=[];
  p.on('request',r=>errors.push(r.url()));p.on('pageerror',e=>errors.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const metrics=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  const source=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
  for(const width of [1180,390,340]){
   await p.setViewportSize({width,height:1520});
   const total=await p.evaluate(({metrics,source})=>{
    let count=0;
    function check(v){if(!v)throw Error('Mismatch at '+count)}
    for(const x of el('group').options){
     el('group').value=x.value;el('group').dispatchEvent(new Event('change'));
     for(const [z,m] of Object.keys(methods).entries()){
      const a=metrics.groups[m][x.value];
      check(el('summary').children[z].querySelector('big').textContent===a.passed+' / '+a.n)
     }
    }
    el('group').value='all';summary();
    const grid=el('matrix').querySelectorAll('button');check(grid.length===50);
    for(let i=0;i<10;i++){
     el('task').value=String(i);el('task').dispatchEvent(new Event('change'));
     for(let j=0;j<5;j++){
      const t=source[i].turns[j];
      el('tabs').children[j].click();check(el('doc').textContent===t.doc);
      grid[i*5+j].click();check(el('doc').textContent===t.doc);check(el('question').textContent===t.q);
      check(el('reference').textContent.includes(t.answers[0]));
      for(const [z,m] of Object.keys(methods).entries()){
       const r=metrics.rows.find(v=>v.i===i&&v.j===j&&v.m===m),c=el('answers').children[z];
       check(c.querySelector('.reply').textContent===(r.answer||'∅'));
       check(c.querySelector('span').textContent===(r.pass?'Pass':'Miss'));
       if(m==='learned'){
        const marks=el('doc').querySelectorAll('mark');
        check(marks.length===(r.sources||[]).length);
        marks.forEach((tag,k)=>check(tag.textContent===t.doc.slice(...r.sources[k].slice(0,2))));
        check(el('formula').textContent.endsWith(r.answer));check(grid[i*5+j].classList.contains(r.pass?'pass':'miss'))
       }
       count++;
      }
      check(document.documentElement.scrollWidth<=innerWidth)
     }
    }
    el('task').value='3';show(4);scrollTo(0,0);return count;
   },{metrics,source});
   assert.equal(total,150);console.log(width,total);
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
