'use strict';
const $=id=>document.getElementById(id);
const icons={
 download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
 print:'M6 9V3h12v6M6 17H3V9h18v8h-3M6 14h12v7H6zM17 11.5h1',
 neural:'M10 3c1 6 2 7 8 8-6 1-7 2-8 8-1-6-2-7-8-8 6-1 7-2 8-8ZM19 2v5m-2.5-2.5h5M19 16v5m-2.5-2.5h5',
 blend:'M15 12a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0Zm7 0a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0Z',
 compass:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM16 8l-2.5 5.5L8 16l2.5-5.5Z',
 bookmark:'M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1Z',
 compare:'M3 5h7v14H3ZM14 5h7v14h-7Z',help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4 2.85q-1 .4-1 2M12 17h.01',
 filter:'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0Zm6 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0Zm-6 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
 arrow:'M4 12h16m-7-7 7 7-7 7',down:'m6 9 6 6 6-6',
 search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5',
 sort:'M6 20V4L2 8m4-4 4 4M17 4v16l4-4m-4 4-4-4',close:'M5 5l14 14M5 19 19 5',
 institution:'M2 9h20L12 3ZM5 12v6m5-6v6m4-6v6m5-6v6M2 21h20',
 book:'M6 2h9l5 5v15H5V2Zm8 0v6h6M9 12h7m-7 4h5',
 check:'M4 12l5 5L20 6',out:'M7 17 18 6M8 6h10v10',
 date:'M3 5h18v16H3ZM3 10h18M8 3v4m8-4v4',plus:'M12 5v14M5 12h14',
};
function ico(name){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 for(const [k,v] of Object.entries({class:'ico',viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))svg.setAttribute(k,v);
 const p=document.createElementNS(svg.namespaceURI,'path');p.setAttribute('d',icons[name]);svg.append(p);return svg;
}
document.querySelectorAll('[data-icon]').forEach(el=>el.replaceWith(ico(el.dataset.icon)));
function add(parent,tag,cls='',text=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=text;parent.append(e);return e;
}
function button(parent,text,fn,cls='text',symbol){
 const b=add(parent,'button',cls,text);b.type='button';b.onclick=fn;if(symbol)b.prepend(ico(symbol));return b;
}
function link(parent,title,url){
 if(!/^https:\/\/(openalex\.org|doi\.org)\//.test(url))return;
 const el=add(parent,'a','link',title);el.href=url;el.rel='noopener noreferrer';el.target='_blank';el.append(ico('out'));
 el.setAttribute('aria-label',title+' (opens in a new tab)');
}
const help={
 keyword:'TF-IDF ranks authors by the words and word pairs in their paper titles.',
 terms:'Expanded terms tries alternative spellings and scientific wording. Check the version used for each result.',
 bm25:'BM25 ranks each author by the title with the strongest keyword evidence.',
 e5:'E5 + filter ranks titles that pass the strict word check. For related wording, choose Semantic E5.',
 balanced:'Balanced combines E5, BM25 and expanded terms. Check which methods support each paper.',
 semantic:'E5 ranks related titles by meaning, even with no shared keywords. These are exploratory leads.',
 fusion:'BM25 + E5 combines lexical and neural rankings, sometimes using different papers.',
 lsa:'LSA uses patterns of words found together across the collection.',
 hybrid:'TF-IDF + LSA averages keyword and latent similarity.',
 abstract:'Abstract terms adds repeated words from a subset of eligible open abstracts from 2021–2023.'
};
const methods=Object.fromEntries([...$('method').options].map(o=>[o.value,o.text]));
Object.assign(methods,{semantic:'Semantic E5',balanced:'Balanced'});
let behaviour='strict';
function selectMode(next){
 behaviour=next;
 for(const b of document.querySelectorAll('#modes button'))b.setAttribute('aria-pressed',String(next===b.dataset.mode));
 $('strictMethod').hidden=next!=='strict';
 $('modeHint').textContent={strict:'Requires matching title words',balanced:'E5 + keywords + related terms',semantic:'Search by meaning with E5'}[next];
 $('query').placeholder=next==='strict'?'Enter a topic or area of expertise':'Describe a research problem in English';
 $('hint').textContent=help[next==='strict'?$('method').value:next];
}
const saved=new Map(),compared=new Map();
let page='',data=[],searched='',mode='',state='idle',suggestion='',limit=10,request=0,toastTimer;
const filters=['institution','year','repeated','joint','orcid'];
const latest=h=>h.papers.reduce((a,b)=>a.date>=b.date?a:b);
const evidenceDate=h=>h.papers.filter(p=>p.all_terms||p.support).reduce((a,p)=>a>p.date?a:p.date,'');
const fmt=n=>n.toLocaleString('en');
const say=text=>{$('toast').textContent=text;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').textContent='',3100)};
const shorten=s=>s.length>62?s.slice(0,60)+'…':s;
// Save the exact evidence seen on bookmark. Opening a shortlist never replays a query.
const storageKey='synapse.shortlist.v1';
let storageIssue='',readBlocked=false;
const strings=xs=>Array.isArray(xs)&&xs.every(x=>typeof x==='string');
function validBookmark(h){
 const x=h?.explanation;
 return x&&Number.isInteger(x.position)&&Number.isFinite(h.score)&&strings([h.id,h.name,h.q,x.kind,x.summary,x.why])&&
  /^https:\/\/openalex\.org\/A\d+$/.test(h.id)&&Object.hasOwn(methods,h.mode)&&(!h.wording||typeof h.wording==='string')&&
  Array.isArray(h.papers)&&h.papers[0]?.support&&h.papers.every(p=>p&&strings([p.id,p.title,p.date])&&
   /^https:\/\/openalex\.org\/W\d+$/.test(p.id)&&strings(p.institutions)&&strings(p.title_terms)&&
   [p.missing,p.extra,p.selected_by].every(v=>v==null||strings(v))&&
   (p.similarity===undefined||Number.isFinite(p.similarity))&&(!p.doi||typeof p.doi==='string'));
}
function restore(){
 try{
  const raw=localStorage.getItem(storageKey);
  const rows=raw===null?[]:JSON.parse(raw);
  if(!Array.isArray(rows)||!rows.every(validBookmark))throw Error();
  saved.clear();
  for(const h of rows)saved.set(h.id,h);
  storageIssue='';readBlocked=false;
 }catch{
  readBlocked=true;
  storageIssue='Cannot read browser storage. Changes last only in this tab. Export before closing.';
 }
}
function persist(){
 if(readBlocked)return;
 try{
  if(saved.size)localStorage.setItem(storageKey,JSON.stringify([...saved.values()]));
  else localStorage.removeItem(storageKey);
  storageIssue='';
 }catch{
  storageIssue='Storage full or unavailable. Changes last only in this tab. Export before closing.';
 }
}
window.addEventListener('storage',e=>{
 if(storageIssue||(e.key!==storageKey&&e.key!==null))return;
 restore();
 if(page==='shortlist')render();
 refreshButtons();
});
function orderedBookmarks(){
 const list=[...saved.values()].reverse();
 const sort=sorters[$('sort').value];
 return sort?list.sort(sort):list;
}
function csvCell(value){
 let text=String(value??'');
 // Quoting alone does not prevent formulas in spreadsheet clients.
 if(/^[\s\u0000-\u001f]*[=+@\-＝＋＠－]/u.test(text)||/^[\t\r\n]/.test(text))text="'"+text;
 return '"'+text.replaceAll('"','""')+'"';
}
function exportCSV(){
 const rows=[['Researcher','OpenAlex author','Latest indexed affiliation','Affiliation date','Original search','Method','Original rank','Supporting paper','Publication date','Affiliation on paper','OpenAlex work','DOI URL','Selected by','E5 cosine','Joint TN-KR paper']];
 for(const h of orderedBookmarks()){
  const current=latest(h);
  for(const p of h.papers.filter(p=>p.support)){
   rows.push([h.name,h.id,current.institutions.join(' | '),current.date,h.q,methods[h.mode],h.explanation.position,
    p.title,p.date,p.institutions.join(' | '),p.id,p.doi?'https://doi.org/'+encodeURI(p.doi):'',
    p.selected_by?.join(' | ')||methods[h.mode],p.similarity?.toFixed(4),p.joint?'Yes':'No']);
  }
 }
 const csv='\uFEFF'+rows.map(row=>row.map(csvCell).join(',')).join('\r\n')+'\r\n';
 const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
 const a=add(document.body,'a');a.href=url;a.download='SYNAPSE-shortlist.csv';a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function printList(){
 const report=$('printList');report.replaceChildren();
 if(page!=='shortlist'||!saved.size)return;
 add(report,'h1','','SYNAPSE · Research shortlist');
 add(report,'p','',saved.size+' saved · '+new Date().toISOString().slice(0,10)+' · OpenAlex publication evidence');
 add(report,'p','','Affiliations are historical. Verify current roles and availability. Similarity cannot establish willingness to collaborate.');
 for(const h of orderedBookmarks()){
  const box=add(report,'section'),current=latest(h);
  add(box,'h2','',h.name);
  add(box,'p','',current.institutions.join(', ')+' · '+current.date);
  link(box,h.id,h.id);
  add(box,'p','','“'+h.q+'” · '+methods[h.mode]+' · Original rank '+h.explanation.position);
  for(const p of h.papers.filter(p=>p.support)){
   const entry=add(box,'div');
   add(entry,'h3','',p.title);
   add(entry,'p','',[p.date,p.institutions.join(', '),p.selected_by?.join(' + '),p.similarity!==undefined?'E5 cosine '+p.similarity.toFixed(4):''].filter(Boolean).join(' · '));
   link(entry,p.id,p.id);
   if(p.doi)link(entry,'https://doi.org/'+p.doi,'https://doi.org/'+encodeURI(p.doi));
  }
 }
}
$('csv').onclick=exportCSV;
$('print').onclick=()=>{printList();window.print()};
window.addEventListener('beforeprint',printList);
window.addEventListener('afterprint',()=>$('printList').replaceChildren());
$('clearSaved').onclick=()=>{
 const box=modal('Clear shortlist?');
 add(box,'p','','Remove all saved profiles and their searches from this shortlist? Downloaded exports and comparisons will remain.');
 const row=add(box,'div','tools');
 button(row,'Cancel',()=>$('modal').close(),'outline').focus();
 button(row,'Clear shortlist',()=>{
  saved.clear();
  try{localStorage.removeItem(storageKey);storageIssue='';readBlocked=false}
  catch{storageIssue='Could not clear browser storage. Only this tab was cleared.'}
  $('modal').close();render();$('heading').focus();say(storageIssue||'Shortlist cleared.');
 },'primary');
};
function countNav(){
 for(const [key,map] of [['savedCount',saved],['compareCount',compared]]){
  $(key).textContent=String(map.size);$(key).hidden=!map.size;
 }
}
function refreshButtons(){
 for(const b of document.querySelectorAll('[data-action]')){
  const isSave=b.dataset.action==='save',on=(isSave?saved:compared).has(b.dataset.key);
  const name=b.dataset.person;
  const desc=isSave?(on?'Remove from shortlist':'Add to shortlist'):(on?'Selected · Remove from comparison':'Compare');
  b.setAttribute('aria-label',desc+' · '+name);b.title=desc;b.setAttribute('aria-pressed',String(on));
  b.replaceChildren(ico(isSave?'bookmark':on?'check':'compare'));
  if(!isSave)b.append(on?'Selected':'Compare');
 }
 countNav();
}
function actions(parent,h){
 for(const action of ['compare','save']){
  const map=action==='save'?saved:compared;
  const b=button(parent,'',()=>{
   const remove=map.has(h.id);
   if(!remove&&map===compared&&map.size>=3){
    say('Compare up to three researchers. Remove one to add another.');
    if($('modal').open)$('dialogStatus').textContent=$('toast').textContent;
    return;
   }
   if(remove)map.delete(h.id);else map.set(h.id,h);
   if(map===saved)persist();
   let msg=h.name+(remove?' removed from ':' added to ')+(map===saved?'shortlist.':'comparison.');
   if(map===saved&&!remove)msg+=' Search and evidence saved in this browser.';
   if(map===saved&&storageIssue)msg=storageIssue;
   refreshButtons();
   if($('modal').open)$('dialogStatus').textContent=msg;
   else say(msg);
   if((page==='shortlist'&&map===saved)||(page==='compare'&&map===compared)){
    render();if(!$('modal').open)$('heading').focus({preventScroll:true});
   }
  },action==='save'?'square':'selectItem');
  Object.assign(b.dataset,{action,key:h.id,person:h.name});
 }
}
function avatar(parent,h){
 const parts=h.name.split(/\s+/);
 const initials=[parts[0],...(parts.length>1?[parts.at(-1)]:[])].map(s=>[...s][0]).join('').toUpperCase();
 const e=add(parent,'span','initials c'+((h.explanation.position-1)%5),initials);
 e.setAttribute('aria-hidden','true');
}
function affiliation(parent,h){
 const p=latest(h);
 const el=add(parent,'div','aff');el.append(ico('institution'));
 add(el,'span','',(p.institutions.join(', ')||'Unknown affiliation')+' · '+p.date.slice(0,4));
}
function paper(parent,p,full=false){
 const box=add(parent,'div','paper'),cap=add(box,'div','meta');
 cap.append(ico('book'),(p.support?'Supporting paper':p.all_terms?'Title with all terms':'Publication')+' · '+p.date.slice(0,4));
 if(p.joint)add(cap,'span','tag','Tunisia–Korea');
 const title=add(box,'h4'),terms=new Set(p.title_terms);
 for(const t of p.title.split(/([\p{L}\p{N}_]+)/u)){
  if(terms.has(t.toLowerCase()))add(title,'mark','',t);else title.append(t);
 }
 if(p.missing?.length)add(box,'p','warn','Partial match. Missing title terms include '+p.missing.join(', ')+'.');
 if(p.similarity!==undefined){
  const signal=add(box,'p','signal','E5 cosine '+p.similarity.toFixed(4)+' · '+(p.title_terms.length?'Shared words include '+p.title_terms.join(', '):'No shared topic words'));
  signal.prepend(ico('neural'));
 }
 if(p.expanded_as)add(box,'p','note','Related wording · “'+p.expanded_as+'”');
 if(p.selected_by)add(box,'p','note','Selected by '+p.selected_by.join(' and '));
 if(p.extra?.length)add(box,'p','note','Shared abstract terms include '+p.extra.join(', ')+'.');
 if(full)add(box,'p','note',p.date+' · '+p.institutions.join(', '));
 const links=add(box,'div','meta');link(links,'OpenAlex',p.id);if(p.doi)link(links,'DOI','https://doi.org/'+encodeURI(p.doi));
}
function details(parent,text){
 const el=add(parent,'details');add(el,'summary','',text);return el;
}
function explanation(parent,h){
 const x=h.explanation;
 add(parent,'p','',x.summary);const d=details(parent,'How was this result ranked?');
 add(d,'p','',x.why);add(d,'p','note','Original rank '+x.position+' · '+methods[h.mode]+' score '+h.score.toFixed(4)+'. Compare scores only within the same query and method. They cannot predict collaboration.');
}
function showCard(h){
 const card=add($('results'),'article');
 const head=add(card,'div','person');avatar(head,h);
 const author=add(head,'div','author');
 button(add(author,'h3'),h.name,()=>profile(h),'');
 affiliation(author,h);actions(head,h);
 if(page==='shortlist')add(card,'p','note','Saved for “'+shorten(h.q)+'” · '+methods[h.mode]);
 const stats=add(card,'div','stats'),x=h.explanation;
 const tag=add(stats,'span','tag'+(h.e5_cosine?' neural':h.papers[0].missing?.length?' warn':''),x.kind);
 if(h.e5_cosine)tag.prepend(ico('neural'));
 const amount=x.matching_titles;
 add(stats,'span','',h.e5_cosine?h.papers.length+' indexed publications':amount+' of '+h.papers.length+' titles with all terms').prepend(ico('book'));
 if(h.wording&&h.wording!==h.q.toLowerCase())add(stats,'span','','Matched using “'+h.wording+'”');
 for(const p of h.papers.filter(p=>p.support))paper(card,p);
 const row=add(card,'div','activity');
 explanation(details(row,'Why this researcher?'),h);
 const view=button(row,'View profile',()=>profile(h),'link');view.append(ico('arrow'));
 view.setAttribute('aria-label','View profile · '+h.name);
}
function modal(title){
 $('toast').textContent='';
 $('dialogTitle').textContent=title;$('body').replaceChildren();
 const live=add($('body'),'div','note');live.id='dialogStatus';live.setAttribute('role','status');
 if(!$('modal').open)$('modal').showModal();
 $('modal').scrollTop=0;$('close').focus();return $('body');
}
function profile(h){
 const box=modal(h.name);affiliation(box,h);
 const row=add(box,'div','tools');actions(row,h);refreshButtons();link(row,'OpenAlex profile',h.id);
 add(box,'p','note','Affiliation from the latest indexed paper. '+(h.orcid?'ORCID listed on OpenAlex. ':'')+'Confirm current role, identity and availability independently.');
 add(box,'h3','','Why this researcher?');
 add(box,'p','note','“'+h.q+'” · '+methods[h.mode]);
 explanation(add(box,'div','reason'),h);
 add(box,'h3','',h.papers.length+' indexed publications');
 for(const p of [...h.papers].sort((a,b)=>Number(b.support)-Number(a.support)||Number(b.all_terms)-Number(a.all_terms)||b.date.localeCompare(a.date)))paper(box,p,true);
}
$('close').onclick=()=>$('modal').close();
$('modal').onclose=()=>{if(document.activeElement===document.body)$('heading').focus({preventScroll:true})};
$('guide').onclick=()=>{
 const box=modal('How it works');
 add(box,'h3','','1. Enter an English topic');
 add(box,'p','','Strict search requires all meaningful words in a short topic, or two thirds for longer requests. Single-word searches require two distinct lead papers. Strict methods include an E5 option with that same title filter.');
 add(box,'p','','Semantic E5 compares meaning across titles without requiring shared keywords. Balanced also uses BM25 and expanded terms. A low similarity score can leave the neural list empty. No minimum number of researchers is guaranteed.');
 add(box,'p','','The pretrained English model intfloat/e5-small-v2 runs locally. It compares 384-dimensional vectors for your query and each eligible title. Cosine similarity is not a probability. Only titles are embedded for live search. Check the paper before acting on a suggestion.');
 add(box,'h3','','2. Inspect the evidence');
 add(box,'p','','Profiles need three connected papers with a shared institution and recurring co-author. OpenAlex affiliations are historical. They do not determine nationality. A previous Tunisian collaboration is optional. A match cannot establish personal identity or willingness to collaborate.');
 const d=details(box,'Search methods');Object.values(help).forEach(s=>add(d,'p','',s));
 add(box,'p','','We prioritise different lead papers. Filters refine up to 20 profiles for Semantic E5 or Balanced, 30 for Expanded terms, and 100 otherwise. The institution filter uses each profile’s latest indexed paper. The year filter uses the newest lead or full title match.');
 add(box,'h3','','3. Save and compare');
 add(box,'p','','Bookmarks save the original query, method and evidence in this browser profile. Anyone using this profile can see them. Export the full shortlist as CSV or use Print / Save PDF. Remove individual bookmarks or clear the shortlist on a shared computer. Comparisons of up to three people reset on reload.');
 add(box,'p','','Search runs locally. The server does not log queries. OpenAlex and DOI links use the internet. The catalogue has a gap in 2024–2025 and cannot establish complete publication histories.');
};
function blank(icon,title,reason){
 const panel=add($('results'),'div','empty');panel.append(ico(icon));add(panel,'h3','',title);add(panel,'p','',reason);
 return add(panel,'div','row');
}
function compare(){
 const people=[...compared.values()];
 if(!people.length){
  const row=blank('compare','Choose researchers to compare','Use Compare on up to three profiles. We’ll keep the original query and evidence with each person.');
  button(row,'Discover researchers',()=>location.hash='discover','primary');return;
 }
 const scrollHelp=add($('results'),'p','scrollHelp','Scroll sideways to compare all '+people.length+' profiles.');
 const box=add($('results'),'div','compareGrid');
 box.tabIndex=0;box.setAttribute('role','region');box.setAttribute('aria-label','Researcher comparison. Scroll horizontally on small screens.');
 box.onkeydown=e=>{
  if(e.target!==box||box.scrollWidth<=box.clientWidth)return;
  const step=box.querySelector('td').getBoundingClientRect().width;
  const offsets={ArrowRight:box.scrollLeft+step,ArrowLeft:box.scrollLeft-step,Home:0,End:box.scrollWidth};
  if(Object.hasOwn(offsets,e.key)){e.preventDefault();box.scrollLeft=offsets[e.key]}
 };
 const table=add(box,'table',['','one','two','three'][people.length]),head=add(add(table,'thead'),'tr');
 add(head,'th','','Researcher').scope='col';
 for(const h of people){
  const th=add(head,'th');th.scope='col';const row=add(th,'div','tools');avatar(row,h);
  const remove=button(row,'',()=>{compared.delete(h.id);render();$('heading').focus()},'square','close');
  remove.setAttribute('aria-label','Remove '+h.name+' from comparison');
  button(th,h.name,()=>profile(h),'link');
 }
 const body=add(table,'tbody');
 for(const [label,fn] of [
  ['Search',(td,h)=>{add(td,'p','',h.q);add(td,'p','meta',methods[h.mode])}],
  ['Affiliation',affiliation],
  ['Evidence',(td,h)=>add(td,'p','',h.explanation.summary)],
  ['Latest matching paper',(td,h)=>td.append(evidenceDate(h))],
  ['Lead publication',(td,h)=>{const p=h.papers[0];add(td,'p','',p.title);link(td,'OpenAlex · '+p.date.slice(0,4),p.id)}],
  ['Joint TN–KR work',(td,h)=>td.append(h.papers.some(p=>p.joint)?'Present in sample':'None in sample')],
  ['Full profile',(td,h)=>button(td,'View profile',()=>profile(h),'link','arrow')]
 ]){
  const tr=add(body,'tr');add(tr,'th','',label).scope='row';
  people.forEach(h=>fn(add(tr,'td'),h));
 }
 if(people.length<3)button($('results'),'Add another researcher',()=>location.hash='discover','outline','plus').id='compareLink';
 scrollHelp.hidden=people.length<2;
}
function included(h){
 return (!$('institution').value||latest(h).institutions.includes($('institution').value))
  &&(! $('year').value||evidenceDate(h).slice(0,4)>=$('year').value)
  &&(!$('repeated').checked||h.explanation.matching_titles>=2)
  &&(!$('joint').checked||h.papers.some(p=>p.joint))
  &&(!$('orcid').checked||h.orcid);
}
const sorters={name:(a,b)=>a.name.localeCompare(b.name),recent:(a,b)=>evidenceDate(b).localeCompare(evidenceDate(a)),depth:(a,b)=>b.explanation.matching_titles-a.explanation.matching_titles};
function render(){
 const disc=page==='discover',comparing=page==='compare';
 document.body.dataset.page=page;
 for(const a of document.querySelectorAll('nav a')){
  if(a.hash==='#'+page)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
 }
 $('discovery').hidden=$('filters').hidden=$('mobileFilters').hidden=!disc;
 $('sort').parentElement.hidden=comparing;
 $('exports').hidden=page!=='shortlist'||!saved.size;
 $('more').hidden=true;$('results').replaceChildren();$('context').hidden=true;
 $('heading').textContent=disc?'Researchers':comparing?'Compare':'Shortlist';
 countNav();
 const context=s=>{$('context').textContent=s;$('context').hidden=false};
 if(comparing){
  context('Compare up to three profiles. Evidence reflects the search used when you selected each researcher.');
  $('status').textContent=compared.size+' selected for comparison.';compare();return;
 }
 if(disc&&state!=='ready'){
  const msg=state==='error'?'Search unavailable. Check that the local launcher is running.':'Searching the local index…';
  $('status').textContent=msg;
  const row=blank('search',state==='error'?'Couldn’t load results':'Finding researchers',msg);
  if(state==='error')button(row,'Retry',()=>$('form').requestSubmit(),'primary');
  return;
 }
 const all=disc?data:[...saved.values()].reverse();
 const filtered=disc?all.filter(included):all;
 const n=filtered.length;
 $('scope').textContent='Filters apply to '+data.length+' returned profiles, up to '+(['balanced','semantic'].includes(mode)?20:mode==='terms'?30:100)+' per search.';
 const count=filters.filter(id=>$(id).value&&($(id).tagName==='SELECT'||$(id).checked)).length;
 $('mobileFilters').lastChild.textContent='Filters'+(count?' ('+count+')':'');
 if(!disc)context(storageIssue||'Saved in this browser profile. Exports include all saved researchers, their original searches and supporting papers.');
 else if(count)context('Showing '+n+' of '+data.length+' returned profiles for “'+shorten(searched)+'”.');
 else if(mode!=='keyword')context(help[mode]);
 if($('query').value.trim()!==searched&&disc)context('Results below are for “'+shorten(searched)+'”. Submit to update.');
 add($('heading'),'span','number',fmt(n));
 $('status').textContent=n+' researchers '+(disc?'for '+searched:'saved');
 if(!n){
  if(!disc){
   const row=blank('bookmark','Your shortlist is empty','Bookmark a researcher to revisit their evidence here.');
   button(row,'Discover researchers',()=>location.hash='discover','primary');
  }else if(all.length){
   button(blank('filter','No results with these filters','The original search returned '+all.length+' profiles.'),'Reset filters',reset,'primary');
  }else{
   const row=blank('search','No matches with enough evidence','Try a shorter English topic or a different spelling. A gap in the local sample does not mean no researcher works in this field.');
   if(suggestion)button(row,'Try “'+suggestion+'”',()=>run(suggestion),'primary');
   if(mode!=='semantic')button(row,'Try Semantic E5',()=>{selectMode('semantic');run(searched)},'outline','neural');
   if(mode!=='terms')button(row,'Try expanded terms',()=>{$('method').value='terms';selectMode('strict');run(searched)},'outline');
  }
  return;
 }
 if(sorters[$('sort').value])filtered.sort(sorters[$('sort').value]);
 filtered.slice(0,limit).forEach(showCard);refreshButtons();
 $('more').hidden=limit>=n;
}
function clearFilters(){
 for(const key of filters){const el=$(key);if(el.tagName==='SELECT')el.value='';else el.checked=false}
 limit=10;
}
function reset(){clearFilters();render()}
function mobile(open){
 $('filters').classList.toggle('open',open);
 $('mobileFilters').setAttribute('aria-expanded',String(open));
}
$('mobileFilters').onclick=()=>{
 const open=!$('filters').classList.contains('open');mobile(open);
 if(open)$('institution').focus();
};
$('filters').onkeydown=e=>{if(e.key==='Escape'&&$('filters').classList.contains('open')){mobile(false);$('mobileFilters').focus()}};
for(const id of [...filters,'sort'])$(id).onchange=()=>{limit=10;render()};
$('reset').onclick=reset;
$('more').onclick=()=>{const first=limit;limit+=10;render();$('results').children[first]?.querySelector('h3 button')?.focus()};
function navigate(){
 $('toast').textContent='';
 page=['shortlist','compare'].includes(location.hash.slice(1))?location.hash.slice(1):'discover';
 limit=10;$('sort').options[0].text=page==='shortlist'?'Last saved':'Relevance';
 if($('modal').open)$('modal').close();
 mobile(false);render();
 if(page==='discover'&&state==='idle')run($('query').value);
}
window.addEventListener('hashchange',()=>{navigate();window.scrollTo(0,0);$('main').focus({preventScroll:true})});
async function run(q){
 const query=q.trim();
 if(!query){$('query').value='';$('query').reportValidity();return}
 const current=++request;
 $('query').value=query;
 searched=query;mode=behaviour==='strict'?$('method').value:behaviour;$('hint').textContent=help[mode];
 clearFilters();mobile(false);$('sort').value='rank';
 $('institution').replaceChildren(new Option('All institutions',''));
 state='loading';data=[];render();
 try{
  const res=await fetch('/search',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({method:mode,query,limit:100})});
  if(!res.ok)throw Error();
  const result=await res.json();if(current!==request)return;
  data=result.hits.map(h=>({...h,mode,q:query}));suggestion=result.suggestion;
  const institutions=new Set(data.flatMap(h=>latest(h).institutions));
  [...institutions].sort((a,b)=>a.localeCompare(b)).forEach(n=>$('institution').add(new Option(n,n)));
  state='ready';
 }catch{if(current===request)state='error'}
 if(current===request&&page==='discover')render();
}
$('form').onsubmit=e=>{e.preventDefault();run($('query').value)};
$('method').onchange=()=>{ $('hint').textContent=help[$('method').value];if($('query').value.trim())run($('query').value) };
$('query').oninput=()=>{
 if(page==='discover'&&$('query').value.trim()!==searched){
  $('context').hidden=false;$('context').textContent='Results below are for “'+shorten(searched)+'”. Submit to update.';
 }else if(state==='ready')render();
};
document.querySelectorAll('#modes button').forEach(b=>b.onclick=()=>{
 selectMode(b.dataset.mode);
 if($('query').value.trim())run($('query').value);
 else{$('query').focus();$('context').hidden=false;$('context').textContent='Enter a topic to run a new search. Previous results are for “'+shorten(searched)+'”.'}
});
document.querySelectorAll('#suggest button').forEach(b=>b.onclick=()=>run(b.textContent));
$('demoE5').onclick=()=>{selectMode('semantic');run('making drinking water from the sea')};
if(document.querySelector('.destination')){
 try{
  const [last,method,selection]=JSON.parse(sessionStorage.getItem('synapse.tab.KR')||'[]');
  if(typeof last==='string'&&last.trim()&&last.length<=500&&['strict','balanced','semantic'].includes(selection)){
   $('query').value=last;
   if([...$('method').options].some(o=>o.value===method))$('method').value=method;
   selectMode(selection);
  }
 }catch{}
}
restore();navigate();
