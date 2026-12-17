const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
const browser=await chromium.launch({channel:'chrome'})
const page=await browser.newPage({viewport:{width:390,height:844},hasTouch:true})
await page.addInitScript(()=>{
 const send=Worker.prototype.postMessage
 Worker.prototype.postMessage=function(...args){
  const start=performance.now()
  this.addEventListener('message',()=>{window.firstReply ??=performance.now()-start},{once:true})
  return send.apply(this,args)
 }
})
const url='http://localhost:4188/My2048/'
page.on('pageerror',e=>console.log('page error',e.message))
if(process.argv[2]==='bench'){
await page.goto(url+'probe.html')
console.log(await page.evaluate(()=>window.run()))
}else{
let models=0,external=0,fail=false
await page.route('**/*',r=>{
const path=r.request().url()
if(!path.startsWith(url)||path.endsWith('/hint')){external++;return r.abort()}
if(path.endsWith('.bin')){models++;if(fail)return r.abort()}
return r.continue()
})
const click=name=>page.getByRole('button',{name,exact:true}).click()
const hint=async()=>{await click('Hint');await page.locator('[data-hint]').waitFor({timeout:7000})}
await page.goto(url)
await page.getByText('Moves: 0').waitFor()
assert.equal(models,0)
const start=Date.now();await hint();console.log('first hint ms',Date.now()-start,'first worker round trip ms', await page.evaluate(()=>window.firstReply));await hint();assert.equal(models,1)
for(const n of ['Autoplay (1×)','2×','10×'])await click(n)
await page.waitForTimeout(900)
await click('Pause')
const count=async()=>Number((await page.getByText(/^Moves:/).innerText()).split(' ')[1])
const n=await count()
assert(n>1)
await page.waitForTimeout(300);assert.equal(await count(),n)
await click('Undo');assert.equal(await count(),n-1)
await click('New Game');assert.equal(await count(),0)
for(const level of ['easy','hard']){
 await click('Settings');await page.locator('select').selectOption(level);await hint()
}
assert.equal(models,1)
await click('Settings');await page.getByRole('checkbox',{name:'Bomb',exact:true}).check();await click('✕')
assert(await page.getByRole('button',{name:'Hint'}).isDisabled())
await click('Settings');await page.getByRole('checkbox',{name:'Bomb',exact:true}).uncheck();await click('✕')
fail=true;await page.reload();await hint();assert.equal(models,2)
assert.equal(external,0)
console.log({n,models,external,checks:'passed'})
}
await browser.close()})().catch(e=>{console.error(e);process.exit(1)})
