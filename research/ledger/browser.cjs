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
   await p.setViewportSize({width,height:1460});
   const total=await p.evaluate(({metrics,source})=>{
    const seen=new Set();
    function check(v){if(!v)throw Error('Mismatch at '+seen.size)}
    for(const relaxed of [false,true])for(const key of ['six','public','main']){
     el('relaxed').checked=relaxed;el('relaxed').dispatchEvent(new Event('change'));
     el('group').value=key;el('group').dispatchEvent(new Event('change'));
     for(const [k,m] of ['index','previous',key==='public'?'forced':'qwen'].entries()){
      const a=metrics.groups[m][key];
      check(el('summary').children[k].querySelector('big').textContent===(relaxed?a.relaxed:a.passed)+' / '+a.n)
     }
     check(el('task').options.length===({main:8,six:6,public:62})[key]);
     for(const opt of el('task').options){
      const i=+opt.value;
      el('task').value=opt.value;el('task').dispatchEvent(new Event('change'));
      source[i].turns.forEach((t,j)=>{
       if(i<8)el('tabs').children[j].click();
       check(el('doc').textContent===t.doc);check(el('question').textContent===t.q);
       check(el('ref').textContent.endsWith(t.gold));
       let k=0;
       for(const m of Object.keys(names)){
        const z=metrics.rows.find(v=>v.i===i&&v.j===j&&v.m===m);
        if(!z)continue;
        const c=el('list').children[k++];
        check(c.querySelector('.out').textContent===(z.answer||'∅'));
        check(c.querySelector('span').textContent===((relaxed?z.relaxed:z.pass)?'Pass':'Miss'));
        if(m==='index'){
         const marks=[...el('doc').querySelectorAll('mark')].map(e=>+e.textContent.replaceAll(',',''));
         check(marks.sort().join()===[...z.selected].sort().join());
         check(el('facts').children.length===z.n)
        }
        seen.add([i,j,m].join('.'))
       }
       check(document.documentElement.scrollWidth<=innerWidth)
      })
     }
    }
    el('task').value=0;show(4);return seen.size
   },{metrics,source});
   assert.equal(total,494);console.log(width,total);
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
