const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
 try{
  const p=await browser.newPage(),errors=[];
  p.setDefaultTimeout(3000);p.on('pageerror',e=>{console.log(e.message); errors.push(e.message)});
  await p.setContent(fs.readFileSync(process.argv[2]||'Neural-route-lab.html','utf8'));
  const value=()=>p.locator('#answer').textContent();
  for(const size of [{width:1180,height:950},{width:390,height:860}]){
   await p.setViewportSize(size);
   await p.locator('#presets button').first().click();
   assert.equal(await value(),'Taupo');

   await p.click('#day');assert.equal(await value(),'Picton');
   for(const [i,s] of ['Taupo','Ottawa','Milan','UNKNOWN','CLARIFY'].entries()){
    await p.locator('#presets button').nth(i).click();
    assert.equal(await value(),s);
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),size.width);
   }
   await p.fill('#rules','Send seeds to Nola. Today only, send seeds to York.');
   await p.fill('#question','Where should seeds go tomorrow?');assert.equal(await value(),'Nola');
  }
  const rows=JSON.parse(fs.readFileSync('stage2-runs/neural/delivery/answers.json'));
  const results=await p.evaluate(rows=>rows.map(r=>runReader(r.rules,r.question)),rows);
  for(const [i,r] of rows.entries()){
   const x=results[i];
   assert.equal(x.answer,r.neural.answer,'answer '+i);
   if(x.clauses){
    assert.deepEqual(x.clauses.map(z=>z.record),r.neural.events);
    assert.deepEqual(x.query.record,[r.neural.day,r.neural.labels]);
    assert.deepEqual(x.support,r.neural.support)
   }
  }
  const history='Default to Riga. Send books to Oslo. Send pens to Rome.';
  const q='Where should books go tomorrow?';
  const probes=[
   ['Route books to Oslo this evening.',q,'CLARIFY'],
   ['Use Oslo by default on request.',q,'CLARIFY'],
   ['Use Oslo by default on receipt of permission.',q,'CLARIFY'],
   ['Use Oslo by default temporarily.',q,'CLARIFY'],
   ['Send books to Oslo for now.',q,'CLARIFY'],
   ['Send books to Oslo as needed.',q,'CLARIFY'],
   ['Use Oslo by default for one day.',q,'CLARIFY'],
   ['Default to Oslo if approved.',q,'CLARIFY'],
   ['If no rule matches use Oslo.',q,'Oslo'],
   [history,'Where should the latter go tomorrow?','CLARIFY'],
   [history,'Where should books as well as pens go tomorrow?','CLARIFY'],
   [history,'Where should an item marked books as well as pens go tomorrow?','CLARIFY'],
   [history,'Where should books and pens go tomorrow?','UNKNOWN']
  ];
  for(const [rules,question,expected] of probes){
   assert.equal(await p.evaluate(([r,q])=>runReader(r,q).answer,[rules,question]),expected);
  }
  assert.deepEqual(errors,[]);
  console.log('Verified 44 cases and extracted records, five examples, edits, both layouts and review probes');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
