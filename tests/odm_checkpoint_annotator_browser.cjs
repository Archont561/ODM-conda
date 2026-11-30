const {chromium} = require('playwright-core');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,args:['--no-sandbox']});
 try {
  const page=await browser.newPage({viewport:{width:1200,height:800}});
  const errors=[]; page.on('pageerror',e=>errors.push(String(e))); page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  await page.goto('file://'+path.resolve('research/checkpoint-annotator/index.html'));
  const image={name:'synthetic.jpg',width:80,height:60};
  const manifest={crs:'EPSG:6346',groups:{one:[image],two:[image]},targets:[{label:'test',role:'checkpoint',x:1,y:2,z:.021,observations:[]}]};
  await page.locator('#manifest').setInputFiles({name:'manifest.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(manifest))});
  await page.getByText('Manifest loaded. Select matching local JPEG files.').waitFor();
  await page.locator('#files').setInputFiles(process.env.CHECKPOINT_SYNTHETIC_JPEG || '/tmp/synthetic.jpg');
  await page.locator('#photo').waitFor({state:'visible'});
  await page.waitForFunction(() => document.querySelector('#status').textContent.startsWith('Viewing'));
  await page.locator('#zoom').evaluate(e=>{e.value='1';e.dispatchEvent(new Event('input'))});
  await page.locator('#photo').click({position:{x:20,y:30}});
  const status=await page.locator('#status').textContent(); assert.match(status,/20, 30/);
  assert.equal(await page.locator('#marker').isVisible(),true);
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#export').click()]);
  const chunks=[]; for await(const chunk of await download.createReadStream()) chunks.push(chunk);
  const edited=JSON.parse(Buffer.concat(chunks)); assert.deepEqual(edited.targets[0].observations,[{image:'synthetic.jpg',px:20,py:30}]);
  assert.deepEqual(errors,[]);
  console.log('::notice::OFFLINE_BROWSER_TEST synthetic local file, image click, export and CSP passed');
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
