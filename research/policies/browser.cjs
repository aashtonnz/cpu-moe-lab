const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await b.newPage(),errors=[];
  p.on('request',r=>errors.push(r.url()));p.on('pageerror',e=>errors.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  for(const width of [1180,390,340]){
   await p.setViewportSize({width,height:1480});
   const size=await p.evaluate(width=>{
    let seen=0;
    function check(v,msg){if(!v)throw Error(msg+' '+seen)}
    function change(id,v){el(id).value=v;el(id).dispatchEvent(new Event('change'))}
    function fit(){check(document.documentElement.scrollWidth<=innerWidth,'width')}
    function verify(x){
     const i=index(),m=model(),k=data.space.indexOf(x),c=item().cases.indexOf(x);
     check(values()===x&&Number(el('case').value)===c,'inputs');
     for(let v=0;v<2;v++){
      const a=el('cards').children[v],j=i*2+v,fields=a.querySelectorAll('dd');
      check(a.querySelector('p').textContent===item().rules[v],'version');
      check(fields[0].textContent===names[data.gold[i][v][k]],'expected');
      check(fields[1].textContent===names[m.rules[j].pred[k]],'prediction');
      check(fields[2].textContent===(c<0?'Untested':names[m.direct[j][c]]),'direct');
      check(a.querySelector('.tag').classList.contains('bad')===(fields[0].textContent!==fields[1].textContent),'verdict');
      seen++
     }
    }
    for(const key of ['small','large']){
     change('model',key);
     for(let j=0;j<6;j++){
      change('budget',j);
      check(el('study').children.length===3,'learners');
      check(+el('study').lastChild.children[2].textContent===data.learning.large.points[j].correct,'feedback');
     }
     for(let j=1;j<=8;j++){
      el('length').value=j;el('length').dispatchEvent(new Event('input'));
      check(el('bars').lastChild.lastChild.textContent===model().costs[j-1].reuse.toFixed(2)+' s','time');fit()
     }
     for(let i=0;i<6;i++){
      change('topic',i);
      for(let c=0;c<8;c++){
       change('case',c);verify(item().cases[c]);fit()
      }
      if(!el('miss').disabled){
       el('miss').click();check(el('cards').querySelector('.bad'),'find error');verify(values());fit()
      }
      if(width===1180){
       for(const x of data.space){
        const toggles=el('facts').querySelectorAll('select');
        for(let n=0;n<5;n++)toggles[n].value=x[n];
        toggles[4].dispatchEvent(new Event('change'));verify(x)
       }
      }
     }
    }
    change('model','large');change('topic',0);change('case',1);change('budget',3);return seen
   },width);
   assert.ok(size>=192);console.log(width,size);
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
