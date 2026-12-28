const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const p=await browser.newPage(),errors=[];
  p.on('pageerror',e=>errors.push(String(e)));p.on('request',r=>errors.push(r.url()));
  await p.setContent(fs.readFileSync(process.argv[2],'utf8'));
  assert.deepEqual(await p.evaluate(()=>data),JSON.parse(fs.readFileSync(process.argv[3],'utf8')));
  for(const width of [1160,390]){
   await p.setViewportSize({width,height:1100});
   await p.evaluate(()=>{show(24);$('draw').value='trial';groups();$('group').value='open';$('budget').value=48;table()});
   if(process.env.CAPTURE)await p.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
   for(const b of [0,8,16,24,32,48]){
    await p.getByRole('button',{name:String(b),exact:true}).click();
    await p.evaluate(b=>{
     [...document.querySelectorAll('article')].forEach((el,i)=>{
      const v=Object.values(data.examples)[i][b];
      if(JSON.stringify([...el.querySelectorAll('.metrics b')].map(x=>x.textContent))!==JSON.stringify([String(v.right),String(v.wrong),String(v.withheld),v.exact?'Yes':'No']))throw Error('example');
      const tiles=el.querySelectorAll('.tile');
      if(tiles.length!==v.cells.length)throw Error('size');
      tiles.forEach((t,j)=>{
       if(t.textContent!==(v.cells[j].length===2?'!':v.cells[j]||'·'))throw Error('cell');
       t.click();if(el.querySelector('.detail').textContent!==t.title)throw Error('detail');
      });
     });
     if(document.documentElement.scrollWidth>innerWidth)throw Error('case overflow')
    },b)
   }
   const count=await p.evaluate(()=>{
    let n=0;
    for(const draw of Object.keys(data.groups)){
     $('draw').value=draw;groups();
     for(const [g,v] of Object.entries(data.groups[draw])){
      $('group').value=g;
      for(const b of steps){
       $('budget').value=b;table();
       const rows=[...$('rows').children];
       const keys=Object.keys(methods).filter(k=>v[b][k]);
       if(rows.length!==keys.length)throw Error('missing method');
       keys.forEach((k,i)=>{
        const val=v[b][k],actual=[...rows[i].cells].slice(1).map(c=>c.textContent);
        const expected=[...val.slice(0,3).map(x=>x.toLocaleString('en-US')),val[3]+' / '+v.n];
        if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error('wrong results');
       });
       if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow');
       n++
      }
     }
    }
    return n
   });
   assert.equal(count,6*Object.values(await p.evaluate(()=>data.groups)).reduce((n,g)=>n+Object.keys(g).length,0))
   console.log(width,'px · 12 case checkpoints and',count,'group views verified')
  }
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
