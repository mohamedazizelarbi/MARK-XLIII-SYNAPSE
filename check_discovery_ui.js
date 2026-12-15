'use strict';
// Fast offline UI contract test. Run check_phase6.py for the live Chrome workflow.
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync('discover.html','utf8'),code=fs.readFileSync('ui/app.js','utf8');
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(ids.length,new Set(ids).size);
for(const [,id] of code.matchAll(/\$\('([\w-]+)'\)/g))assert(ids.includes(id)||id==='dialogStatus','Missing #'+id);
for(const [,file] of (html+fs.readFileSync('ui/app.css','utf8')).matchAll(/\/ui\/([\w.-]+)/g))assert(fs.existsSync('ui/'+file));
assert.equal(html.match(/<select id="method"[^>]*>([\s\S]*?)<\/select>/)[1].match(/<option /g).length,8);
assert(!code.includes('.innerHTML'));
new vm.Script(code);
const ctx=vm.createContext({});
vm.runInContext(code.slice(code.indexOf('const latest='),code.indexOf('const say=')),ctx);
assert.equal(vm.runInContext("evidenceDate({papers:[{date:'2021',support:true},{date:'2022',all_terms:true},{date:'2026'}]})",ctx),'2022');
console.log('Passed offline UI structure, file, method and evidence-date checks');
