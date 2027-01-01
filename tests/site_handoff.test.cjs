const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const {decodeHandoff, HANDOFF_MAX_BYTES} = require("../web/handoff.js");
const source = fs.readFileSync(require.resolve("../web/handoff.js"), "utf8");
const doc = {format:"poe2-navigator-profile", version:1, name:"Герой 🧭", progress:{}, build:null};
const fragment = "#navigator-profile=" + Buffer.from(JSON.stringify(doc)).toString("base64url");
test("UTF-8 profile round trip and invalid fragments", () => {
  assert.deepEqual(decodeHandoff(fragment), doc);
  assert.equal(decodeHandoff("#other"), null);
  for (const hash of ["#navigator-profile=", "#navigator-profile=a", "#navigator-profile=%%",
                      "#navigator-profile=" + "a".repeat(HANDOFF_MAX_BYTES * 2)])
    assert.throws(() => decodeHandoff(hash));
});
test("fragment is removed before preview; reject does not apply", () => {
  const events = [], nodes = Object.fromEntries(["handoff","handoffMessage","handoffAccept","handoffReject","msg"].map(
    k => [k, {hidden:true, textContent:""}]));
  const ctx = {location:{hash:fragment, pathname:"/", search:""},
    history:{replaceState(){events.push("scrub")}},
    document:{getElementById:k=>nodes[k]}, atob, TextDecoder, Uint8Array,
    validate(x){events.push("validate");return x}, dirty:false, doc:null, previous:null,
    buildView(){events.push("render")}, render(){events.push("render")},
    $:k=>nodes[k], confirm:()=>false};
  vm.runInNewContext(source,ctx);
  assert.deepEqual(events, ["scrub","validate"]);
  assert.equal(nodes.handoff.hidden,false);
  nodes.handoffReject.onclick();
  assert.equal(ctx.doc,null);
  assert.equal(nodes.handoff.hidden,true);
});
