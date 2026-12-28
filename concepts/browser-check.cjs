const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const cases = JSON.parse(fs.readFileSync(path.join(__dirname,'independent.json')));
const html = fs.readFileSync(process.argv[2] || 'Concept-lab.html','utf8');
const runs = process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3])) : null;
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM,headless:true,args:['--no-sandbox','--disable-gpu']});
  try{
    const page=await browser.newPage();
    const errors=[];
    page.on('pageerror',e=>errors.push(String(e)));
    page.on('request',req=>errors.push(req.url()));
    for(const width of [1180,390]){
      await page.setViewportSize({width,height:900});
      await page.setContent(html);
      if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+width+'.png',fullPage:true});
      for(const [j,row] of cases.entries()){
        await page.selectOption('#subject',String(j));
        const check=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        const answer=()=>page.textContent('#answer');
        await check();
        assert.equal(await answer(),'Yes');
        assert.deepEqual(await page.evaluate(()=>data.rules[bits.indexOf(current())]),row.path);
        const original=await page.textContent('#proofs');
        const trace=await page.evaluate(()=>history.map(h=>({pair:d.questions[h.i].slice(0,2),yes:d.questions[h.i][2],left:pop(h.mask)})));
        if(runs)assert.deepEqual(trace,runs[j].results.scratch.trace);
        await page.click('#reset');
        assert.equal(await answer(),'Unknown');
        await page.click('#next');
        await page.click('#undo');
        assert.equal(await page.locator('#log tr').count(),0);
        for(const q of trace){
          await page.click('#next');
          assert.equal(await page.textContent('#log tr:last-child td:last-child'),String(q.left));
        }
        assert(await page.isDisabled('#next'));
        await page.click('#undo');
        await page.click('#finish');
        let steps=0;
        while(await page.locator('.proof button').count()){
          assert.equal(await answer(),'Yes');
          await page.locator('.proof button').first().click();
          await check();
          assert(++steps<10);
        }
        if(j===1)assert.equal(steps,3);
        assert.equal(await answer(),'No');
        await page.click('#restore');
        assert.equal(await answer(),'Yes');
        assert.equal(await page.textContent('#proofs'),original);
      }
      await page.goto('about:blank');
    }
    assert.deepEqual(errors,[]);
    console.log('Six subjects at two widths, including learning, undo, edits and restoration passed.'+(runs?' Traces match Python.':''));
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
