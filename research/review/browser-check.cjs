const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),issues=[];
  p.on('request',r=>issues.push(r.url()));p.on('pageerror',e=>issues.push(e.toString()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const m=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await p.setViewportSize({width,height:980});
   await p.evaluate(()=>{group='all';$('base').value='direct';$('alt').value='tools';$('bw').value=50;$('bytes').value='693.37';budget();speed(1);paint()});
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   const n=await p.evaluate(exp=>{
    let count=0;
    for(const [key,s] of Object.entries(exp.pairs)){
     const [b,a]=key.split('-');$('base').value=a;$('alt').value=b;paint();
     const t=[...$('outcomes').querySelectorAll('.number')].map(x=>+x.textContent);
     if(JSON.stringify(t)!==JSON.stringify([s.won,s.lost,s.both,s.neither]))throw Error('pair');
    }
    for(const tab of $('tabs').children){
     tab.click();
     const g=d.groups.indexOf(tab.value);
     const expected=k=>g<0?exp.methods[k].correct:exp.methods[k].by_group[g];
     for(const a of d.arms)for(const b of d.arms){
      $('base').value=a;$('alt').value=b;paint();
      const [win,lost,both,neither]=[...$('outcomes').querySelectorAll('.number')].map(x=>+x.textContent);
      if(win+both!==expected(b)||lost+both!==expected(a)||win+lost+both+neither!==(g<0?96:24))throw Error('incorrect pair');
      [...$('score').rows].forEach((row,j)=>{
       if(parseInt(row.cells[1].innerText)!==expected(d.arms[j]))throw Error('row')
      });
      if(document.documentElement.scrollWidth>innerWidth)throw Error('page overflow');
      count++
     }
    }
    for(const btn of $('depth').children){
     btn.click();const i=Number(btn.dataset.index);
     for(const v of Object.values(exp.speed))if(!$('speeds').textContent.includes(v[i].toFixed(1)))throw Error('speed')
    }
    for(const w of [20,50,180])for(const opt of $('bytes').options){
     $('bytes').value=opt.value;$('bw').value=w;$('bw').dispatchEvent(new Event('input'));
     if(!$('cost').textContent.includes((Number(opt.value)/w).toFixed(2)))throw Error('budget')
    }
    return count
   },m);
   assert.equal(n,320);
   console.log(width,'px ·',n,'comparisons, both depths and nine budgets verified')
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
