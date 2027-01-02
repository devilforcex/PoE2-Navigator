/* Optional real-browser acceptance check. Requires Playwright and its browser.
   Run after web/build.cjs. No game data, accounts, or external requests. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const http=require('node:http');
const path=require('node:path');
const {deflateSync}=require('node:zlib');
const {chromium,firefox}=require('playwright');
const root=path.resolve(__dirname,'../web/public');
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8',
  '.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8'};
const server=http.createServer((req,res)=>{
  const pathname=new URL(req.url,'http://localhost').pathname;
  if(pathname==='/api/auth'){res.writeHead(200,{'content-type':'application/json'});res.end('{"steamId":null}');return;}
  const file=path.resolve(root,'.'+(pathname==='/'?'/index.html':pathname));
  if(!file.startsWith(root+path.sep)){res.writeHead(403);res.end();return;}
  fs.readFile(file,(err,bytes)=>{
    if(err){res.writeHead(404);res.end();return;}
    res.writeHead(200,{'content-type':mime[path.extname(file)]||'application/octet-stream'});res.end(bytes);
  });
});
const xml=`<PathOfBuilding2>
<Build className="Ranger" ascendClassName="Deadeye" level="40"><PlayerStat stat="Life" value="1200"/></Build>
<Skills activeSkillSet="1"><SkillSet id="1"><Skill enabled="true"><Gem nameSpec="Lightning Arrow" level="12"/><Gem nameSpec="Martial Tempo" level="8"/></Skill></SkillSet></Skills>
<Items activeItemSet="1"><Item id="1">Rarity: RARE
Dusk Crown
Iron Crown
Armour: 123
Quality: +20%
Sockets: S S
Rune: None
Rune: Iron Rune
LevelReq: 42
Item Level: 70
Implicits: 1
{implicit}+12 to Armour
{prefix}{crafted}+18 to maximum Life
{suffix}10% increased Cold Resistance while moving
Corrupted</Item><Item id="2">Rarity: UNIQUE
Test Relic
Golden Charm
Implicits: 0
{prefix}+4 to Strength</Item>
<ItemSet id="1"><Slot name="Helmet" itemId="1"/><Slot name="Charm 1" itemId="2"/></ItemSet></Items>
</PathOfBuilding2>`;
const sizes=[[390,844],[768,1024],[1280,720],[1366,768],[1920,1080],[1920,1200],
  [2560,1440],[2560,1600],[3440,1440],[3840,2160]];
async function run(){
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const port=server.address().port,engine=process.env.BROWSER==='firefox'?firefox:chromium;
  const opts={headless:true};
  if(engine===chromium&&process.env.CHROMIUM_PATH)opts.executablePath=process.env.CHROMIUM_PATH;
  const browser=await engine.launch(opts);
  try{
    for(const [width,height,zoom=1] of [...sizes,[1920,1080,1.5]]){
      const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1});
      const errors=[];page.on('pageerror',e=>errors.push(e.message));
      await page.route('**/*',route=>{
        const url=new URL(route.request().url());
        return url.hostname==='127.0.0.1'?route.continue():route.abort();
      });
      await page.goto('http://127.0.0.1:'+port);
      const id=await page.evaluate(()=>catalog[0].id);
      const profile={format:'poe2-navigator-profile',version:1,name:'Synthetic test',
        progress:{active:[],done:[],selected:id,only_active:false,altars:0},build:{xml}};
      await page.locator('#file').setInputFiles({name:'synthetic.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(profile))});
      await page.locator('#hero').click();
      if(zoom!==1)await page.evaluate(z=>{document.documentElement.style.zoom=String(z);},zoom);
      const cards=page.locator('.nbv-gear-card');
      assert.equal(await cards.count(),2);
      const before=await cards.first().boundingBox();
      await cards.first().click();
      const dlg=page.locator('dialog.nbv-item-inspector');
      assert.equal(await dlg.evaluate(d=>d.open),true);
      assert.equal(await dlg.locator('.nbv-item-title').textContent(),'Dusk Crown');
      assert.equal(await dlg.locator('.nbv-socket[data-state=empty]').count(),1);
      assert.equal(await dlg.locator('.nbv-socket[data-state=filled]').count(),1);
      assert.equal(await dlg.locator('.nbv-raw-item').evaluate(d=>d.open),false);
      const box=await dlg.boundingBox();
      const widths=await page.evaluate(()=>({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
      assert.ok(widths.scroll<=widths.client+1,`horizontal page overflow at ${width}x${height} zoom ${zoom}: ${JSON.stringify(widths)}`);
      assert.ok(box.x>=-1&&box.y>=-1&&box.x+box.width<=width+1&&box.y+box.height<=height+1,
        `drawer exceeds viewport at ${width}x${height} zoom ${zoom}: ${JSON.stringify(box)}`);
      const drawerWidth=await dlg.evaluate(d=>({client:d.clientWidth,scroll:d.scrollWidth}));
      assert.ok(drawerWidth.scroll<=drawerWidth.client+1,'drawer horizontal overflow');
      await page.keyboard.press('Escape');
      assert.equal(await dlg.evaluate(d=>d.open),false);
      assert.equal(await cards.first().getAttribute('aria-expanded'),'false');
      assert.equal(await cards.first().evaluate(b=>b===document.activeElement),true);
      const after=await cards.first().boundingBox();
      assert.equal(after.width,before.width,'opening drawer must not resize cards');
      if(width===390&&zoom===1){
        const nextXml=xml.replace('className="Ranger"','className="Warrior"').replace('Dusk Crown','Red Crown');
        const code=deflateSync(Buffer.from(nextXml)).toString('base64url');
        await page.locator('#pobOpen').click();
        const importer=page.locator('.pob-dialog');
        await importer.locator('textarea').fill('<PathOfBuilding><Build/></PathOfBuilding>');
        await importer.getByRole('button',{name:'Преглед',exact:true}).click();
        await page.waitForFunction(()=>document.querySelector('.pob-status').textContent.length>0);
        assert.equal(await importer.getByRole('button',{name:'Зареди в текущия профил'}).isEnabled(),false);
        await importer.locator('textarea').fill(code);
        await importer.getByRole('button',{name:'Преглед',exact:true}).click();
        await page.waitForFunction(()=>!document.querySelector('.pob-dialog button.primary').disabled);
        assert.equal(await importer.getByRole('button',{name:'Зареди в текущия профил'}).isEnabled(),true);
        await importer.getByRole('button',{name:'Зареди в текущия профил'}).click();
        assert.match(await page.locator('.nbv-intro h2').innerText(),/Warrior/);
        await page.locator('#pobUndo').click();
        assert.match(await page.locator('.nbv-intro h2').innerText(),/Ranger/);
        await page.locator('#inspect').click();
        const restored=JSON.parse(await page.locator('#json').inputValue());
        assert.deepEqual(restored.progress,profile.progress);
        assert.equal(restored.build.xml,xml);
        await page.locator('#export').getByRole('button',{name:'Затвори'}).click();
      }
      assert.deepEqual(errors,[]);
      console.log(`PASS ${width}x${height} @ ${zoom}`);
      await page.close();
    }
  }finally{await browser.close();await new Promise(resolve=>server.close(resolve));}
}
run().catch(e=>{console.error(e);server.close();process.exitCode=1;});
