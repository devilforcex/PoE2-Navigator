const fs = require('node:fs');
const {randomBytes} = require('node:crypto');
fs.mkdirSync('public', {recursive:true});
for (const name of ['index.html','site-ui.css','art-catalog.js','art-catalog.json','item-detail.js','build-view.js','build-view.css','build-variants.js','passive-view.js','passive-view.css','pob-import.js','atlas.js','handoff.js','sync-ui.js','catalog.js','markets.js','login.js']) {
  fs.copyFileSync(name, 'public/' + name);
}
// One key per deployment, shared across function instances, never in public/.
if (!fs.existsSync('session.key')) fs.writeFileSync('session.key', randomBytes(32), {mode:0o600});
