const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));
  page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const results=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  for(const width of [1180,390]){
   await page.setViewportSize({width,height:1060});
   const n=await page.evaluate(results=>{
    let count=0;
    function check(x){if(!x)throw Error('Mismatch at '+count)}
    for(const button of el('groups').children){
     button.click();const g=button.dataset.g;
     check(el('pair').options.length===results.groups[g].S.n/2);
     for(const [id,methods] of [['live','SBWL'],['controls','XFC']]){
      for(const [j,m] of [...methods].entries()){
       const row=el(id).children[j].children,a=results.groups[g][m];
       check(row[1].textContent===a.right+'/'+a.n&&row[2].textContent===a.full+'/'+a.n);
       check(row[3].textContent===a.pairs+'/'+a.n/2);
       check(row[4].textContent===(id==='live'?a.seconds.toFixed(1)+' s':'—'));
      }
     }
     for(const opt of el('pair').options){
      el('pair').value=opt.value;el('pair').dispatchEvent(new Event('change'));
      for(const method of el('other').options){
       el('other').value=method.value;el('other').dispatchEvent(new Event('change'));
       for(const [j,card] of [...el('examples').children].entries()){
        const r=results.records[2*Number(opt.value)+j];
        check(card.children[1].textContent===r.question);
        for(const [k,m] of ['L',method.value].entries()){
         const row=r.answers[m],text=r.texts[row.key],section=card.children[k+2];
         check(section.querySelector('p').textContent===text.text.trim());
         check(section.querySelector('small').textContent===text.review);
         check(section.querySelector('.tag').classList.contains(row.full?'ok':row.right?'partial':'bad'));
        }
       }
       check(document.documentElement.scrollWidth<=innerWidth);count++;
      }
     }
    }
    el('other').value='X';group('all');return count;
   },results);
   assert.equal(n,144);console.log(width,n,'comparisons checked');
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
