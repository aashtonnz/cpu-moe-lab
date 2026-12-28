const fs=require('node:fs'),assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage(),issues=[];
  page.on('request',r=>issues.push(r.url()));page.on('pageerror',e=>issues.push(e.toString()));
  await page.setContent(fs.readFileSync(process.argv[2],'utf8'));
  const [main,extra]=process.argv.slice(3).map(p=>JSON.parse(fs.readFileSync(p,'utf8')));
  for(const width of [1180,390]){
   await page.setViewportSize({width,height:1000});
   const n=await page.evaluate(({main,extra})=>{
    let count=0;
    function check(x){if(!x)throw Error('Mismatch at '+count)}
    for(const p of [0,1]){
     el('mode').children[p].click();
     for(const [j,m] of [...(p?'SAG':'SABGXD')].entries()){
      const row=el('rows').children[j].children,stats=p?extra.stats[m]:main.groups.all[m];
      check(row[1].textContent===stats.choices+'/24'&&row[2].textContent===stats.full+'/24');
      check(row[3].textContent===stats.pairs+'/12');
      check(row[4].textContent===('SAB'.includes(m)?stats.seconds.toFixed(1)+' s':'—'));
     }
     for(let i=0;i<24;i++){
      el('case').value=Math.floor(i/2);el('case').dispatchEvent(new Event('change'));el('side').children[i%2].click();
      for(const other of el('other').options){
       el('other').value=other.value;el('other').dispatchEvent(new Event('change'));
       check(el('question').textContent===main.records[i].q);
       for(const [j,m] of ['A',other.value.toUpperCase()].entries()){
        const card=el('cards').children[j],record=(p?extra.replies[i]:main.records[i].methods)[m];
        check(card.querySelector('.box').textContent===(record.note||'No work note'));
        check(card.querySelector('.answer').textContent===(record.text.trim()||'[empty]'));
        check(card.querySelector('.context').textContent===record.comment);
        check(card.querySelector('.tag').classList.contains(record.full?'good':record.decision?'partial':'bad'));
       }
       check(document.documentElement.scrollWidth<=innerWidth);count++;
      }
     }
    }
    el('case').value=0;side=0;mode(false);return count;
   },{main,extra});
   assert.equal(n,168);console.log(width,n,'comparisons verified');
   if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png'});
  }
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
