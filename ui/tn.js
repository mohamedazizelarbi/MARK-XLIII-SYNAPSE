'use strict';
(()=>{
const $=id=>document.getElementById(id), prefix='synapse.ieum.TN.efefa69e9fff5563.86c.';
let storageError=false;
function read(k,def){try{return JSON.parse(localStorage.getItem(prefix+k)??'null')??def}catch{return def}}
function store(k,val){try{localStorage.setItem(prefix+k,JSON.stringify(val))}catch{storageError=true}}
let ko=read('lang','ko')!=='en';
const t=(k,e)=>ko?k:e;
function el(p,tag,txt,cls){let a=document.createElement(tag);if(cls)a.className=cls;a.textContent=txt||'';p.append(a);return a}
function btn(p,txt,fn,pressed){let a=el(p,'button',txt);a.type='button';a.onclick=fn;if(pressed!==undefined)a.setAttribute('aria-pressed',pressed);return a}
function link(p,txt,url,cls){let a=el(p,'a',txt,cls);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a}
const validQuery=x=>x&&typeof x.q==='string'&&x.q.length<=240&&(!x.fix||typeof x.fix==='string');
const valid=x=>validQuery(x)&&x.destination==='TN'&&/^https:\/\/openalex\.org\/A\d+$/.test(x.author)&&/^https:\/\/openalex\.org\/W\d+$/.test(x.work)&&
 typeof x.source==='string'&&(x.source===x.work||/^https:\/\/doi\.org\/10\./i.test(x.source))&&
 [x.name,x.date,x.title,x.english].every(v=>typeof v==='string'&&v.length)&&x.institutions&&Object.keys(x.institutions).length&&Array.isArray(x.abstract_terms)&&Array.isArray(x.matched)&&Array.isArray(x.missing)&&x.ranks;
function load(k,check){const xs=read(k,[]);return Array.isArray(xs)?xs.filter(check):[]}
const saved=load('saved',valid),comp=load('compare',valid).slice(0,3),queries=load('queries',validQuery);
let current=null,rows=[],seq=0,state='idle',composing=false;
const page=()=>['shortlist','compare'].includes(location.hash.slice(1))?location.hash.slice(1):'discover';
function labels(){
 document.documentElement.lang=ko?'ko':'en';
 document.dispatchEvent(new Event('synapse-language'));
 document.title=t('이음 | 튀니지 연구자 검색','Find researchers in Tunisia')+' · MARK XLII — SYNAPSE · IEUM';
 const labels={lang:t('English','한국어'),help:t('도움말','Guide'),target:t('연구자 소속 국가','Find researchers in'),country:t('튀니지','Tunisia'),other:t('대한민국 · 영어 검색 →','South Korea · English →'),heroTitle:t('함께 연구할 파트너를 찾으세요.','Find a research partner.'),
 sub:t('튀니지 소속 이력이 있는 연구자 6,125명을 한국어나 영어로 검색하세요.','Search 6,125 profiles with Tunisian affiliations in Korean or English.'),
 go:t('검색','Search'),apply:t('다시 검색','Search again'),label:t('번역된 전문 용어를 확인하고 수정하세요','Check technical terms and edit the English wording'),
 foot:t('이음 · 한국어판 8.6C · OpenAlex · 2010–2023년 및 2026년 논문 기준. 현재 소속과 협업 가능 여부는 직접 확인하세요.','IEUM · Korean edition 8.6C · OpenAlex papers from 2010–2023 and 2026. Confirm current affiliation and availability.'),
 close:t('닫기','Close'),infoTitle:t('검색 안내','How search works'),
 infoBody:t('이음 · 한국어판 8.6C · 모든 검색은 이 기기에서 처리됩니다.\n\n한국어 검색어를 전문 용어 사전 또는 NLLB로 영어로 변환합니다. 뜻이 다르면 영어 검색어를 수정하세요. E5와 BM25로 논문 제목을 검색하고 BM25로 초록 13,771건도 검색합니다. 유사한 전문 용어를 묶고 최근 연구에 가산점을 줍니다. 검색어와 일치하는 개념이 있는 논문만 표시합니다.\n\n연구자마다 근거 논문 한 편을 표시합니다. 관련 논문은 일부 개념만 다루거나 다른 기술을 포함할 수 있습니다. 원문을 확인하세요.\n\n저장한 검색어와 연구자는 이 브라우저에만 보관됩니다. 대한민국 연구자는 영어 화면에서 검색하세요.','IEUM · Korean edition 8.6C · Searches run on this device.\n\nA glossary or NLLB interprets Korean. Edit the English wording if needed. E5 and BM25 rank titles. BM25 also searches 13,771 available abstracts. Equivalent technical terms are grouped. Recent work receives a small bonus. Each visible lead must share a concept with the interpreted request.\n\nOne paper supports each profile. Related evidence may omit a concept or include a different technology. Check the source paper.\n\nSaved searches and profiles stay in this browser. Use the English workspace to search South Korea.')};
 for(const [id,v] of Object.entries(labels))$(id).textContent=v;
 $('query').placeholder=t('연구 주제 또는 전문 분야 입력','Enter a topic or research speciality');
 $('query').setAttribute('aria-label',$('query').placeholder);
 document.querySelector('nav').setAttribute('aria-label',t('작업 공간','Workspace'));
 document.querySelector('.tun').lastChild.textContent=t('튀니지','Tunisia');
 document.querySelector('.kor').lastChild.textContent=t('대한민국','South Korea');
 $('flights').setAttribute('aria-label',t('튀니지와 대한민국 간 항공편 표시','Show flights between Tunisia and South Korea'));
 $('examples').replaceChildren();
 el($('examples'),'span',t('예시','Try'));
 for(const q of (ko?['무선 센서 네트워크','태양광 PV 발전 시스템','유방암']:['Wireless sensor networks','Solar power systems','Breast cancer']))btn($('examples'),q,()=>run(q));
}
function persist(){store('saved',saved);store('compare',comp);store('queries',queries);render()}
function toggle(arr,x){
 const n=arr.findIndex(v=>v.author===x.author);
 if(n>=0)arr.splice(n,1);else if(arr===comp&&arr.length>=3){$('status').textContent=t('최대 3명까지 비교할 수 있습니다.','Compare up to three profiles.');return}
 else arr.push(x);
 persist()
}
const related=x=>x.evidence==='related';
const evidence=x=>x.abstract_terms.length?(related(x)?t('초록 일부 일치','Partial abstract support'):t('초록 근거 포함','Includes abstract evidence')):related(x)?t('관련 논문','Related evidence'):t('핵심 용어 일치','Term coverage');
const org=x=>Object.values(x.institutions).join(' · ');
function card(x){
 const box=el($('list'),'article','','lead'), head=el(box,'div','','line');
 el(head,'span',evidence(x),'eyebrow'+(related(x)?' related':''));
 el(head,'small',x.date+' · '+x.author.split('/').pop());
 link(el(box,'h3'),x.name,x.author);
 el(box,'p',t('논문 발표 당시 소속 · ','Affiliation on paper · ')+org(x));
 link(box,x.title+' ↗',x.source,'paper');
 const meta=el(box,'div','','meta85');
 el(meta,'p',t('검색어 · ','Query · ')+x.q+(x.q===x.english?'':' → '+x.english));
 el(meta,'p',t('제목의 관련 개념 · ','Concepts in title · ')+(x.matched.join(', ')||t('일치하는 용어 없음','No matching terms')));
 if(x.abstract_terms.length)el(meta,'p',t('초록에서 확인 · ','Additional concepts in abstract · ')+x.abstract_terms.join(', '));
 if(x.date<'2021')el(meta,'p',t('2021년 이전 자료입니다. 최근 연구를 확인하세요.','Published before 2021. Check for recent work.'),'muted');
 if(x.missing.length)el(meta,'p',t('검색된 자료에서 미확인 · ','Unconfirmed in indexed text · ')+x.missing.join(', '));
 else if(related(x))el(meta,'p',t('복합 기술을 다룹니다. 요청한 방식과 일치하는지 확인하세요.','Hybrid technology. Check whether the method fits your request.'));
 const modes={multi:t('다국어 E5','Multilingual E5'),e5:t('영어 E5','English E5'),bm25:'BM25',abstract:t('초록 BM25','Abstract BM25')};
 el(meta,'p',t('논문 순위 · ','Paper ranks · ')+Object.entries(x.ranks).map(([m,n])=>modes[m]+' #'+n).join(' · '),'muted');
 const actions=el(box,'div','','line');
 for(const [arr,on,off] of [[saved,t('저장 취소','Remove bookmark'),t('저장','Save')],[comp,t('비교 해제','Remove comparison'),t('비교 추가','Compare')]]){
  const active=arr.some(v=>v.author===x.author);
  btn(actions,active?on:off,()=>toggle(arr,x),active)
 }
}
function csv(data){
 const table=[ko?['국가','연구자','연구자 ID','논문 발표 당시 소속','날짜','검색어','영어 검색어','근거','제목','논문 ID','출처','제목 개념','초록 추가 개념','미확인 개념']:['Country','Researcher','Author ID','Affiliation on paper','Date','Query','English interpretation','Evidence','Title','Work ID','Source','Title concepts','Additional abstract concepts','Unconfirmed concepts']];
 for(const x of data)table.push(['TN',x.name,x.author,org(x),x.date,x.q,x.english,evidence(x),x.title,x.work,x.source,x.matched.join(' | '),x.abstract_terms.join(' | '),x.missing.join(' | ')]);
 const cell=s=>'"'+(/^\s*[=+@-]/.test(s)?"'":'')+s.replaceAll('"','""')+'"';
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\uFEFF'+table.map(r=>r.map(cell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 a.download='SYNAPSE-TN-'+page()+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
function render(){
 const p=page(),search=p==='discover',compare=p==='compare',data=search?rows:compare?comp:saved;
 const names=[t('연구자 검색','Discover'),t('저장 목록','Shortlist'),t('비교','Compare')];
 [$('explore'),$('saved'),$('compare')].forEach((a,i)=>{a.textContent=names[i]+(i?' ('+[0,saved.length,comp.length][i]+')':'');if(a.hash==='#'+p)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
 $('discovery').hidden=!search;
 $('review').hidden=!search||!current||['english','invalid'].includes(current.route);
 $('route').textContent=({manual:t('직접 수정','Edited'),terms:t('전문 용어 사전','Technical glossary'),nllb:'NLLB',assisted:t('전문 용어 사전 + NLLB','Glossary + NLLB'),unsupported:t('근거 부족','Limited evidence'),needs_translation:t('영어 입력 필요','English required')})[current?.route]||'';
 const actions=$('searchActions');actions.replaceChildren();actions.hidden=!search;
 if(search){
  if(current&&current.english){
   const i=queries.findIndex(x=>x.q===current.q&&x.fix===current.fix);
   btn(actions,i<0?t('검색어 저장','Save search'):t('검색어 삭제','Forget search'),()=>{if(i<0)queries.push({q:current.q,fix:current.fix});else queries.splice(i,1);persist()},i>=0)
  }
  for(const x of queries)btn(actions,x.q+(x.fix?' → '+x.fix:''),()=>run(x.q,x.fix));
 }
 $('heading').textContent=(search?t('연구자','Researchers'):compare?names[2]:names[1])+' · '+data.length;
 $('export').replaceChildren();
 if(data.length){btn($('export'),t('CSV 내보내기','Export CSV'),()=>csv(data));btn($('export'),t('인쇄 / PDF 저장','Print / Save PDF'),()=>window.print())}
 $('list').replaceChildren();$('list').className=compare?'grid85':'';
 $('status').textContent=storageError?t('브라우저 저장을 사용할 수 없습니다.','Browser storage unavailable.'):search?state==='busy'?t('이 기기에서 검색 중입니다. 첫 실행은 몇 초 걸릴 수 있습니다.','Searching locally. First use may take several seconds.'):current?t('이음 · 검색어 “','IEUM · Results for “')+current.q+'”':t('이음 · 한국어판 8.6C · 이 기기에서만 검색합니다.','IEUM · Korean edition 8.6C · Local search only.'):t('튀니지 소속 연구자 · 최대 3명 비교','Tunisia · Compare up to three profiles');
 data.forEach(card);
 if(!data.length){
  const msg=!search?compare?t('검색 결과에서 비교할 연구자를 추가하세요.','Add profiles to compare from your results.'):t('검색 결과에서 연구자를 저장하세요.','Save a researcher from your results.'):
  state==='busy'?'':state==='error'?t('검색에 실패했습니다. 다시 시도하세요.','Search failed. Please try again.'):state==='idle'?t('주제를 입력하거나 위의 예시를 선택하세요.','Enter a topic or choose an example above.'):
  current?.route==='needs_translation'?t('위에 영어 검색어를 입력하세요.','Enter the English wording above.'):t('추천할 근거가 부족합니다. 다른 전문 용어나 영어 표현으로 다시 검색하세요.','Insufficient evidence. Try a different technical term or revise the English wording.');
  if(msg)el($('list'),'p',msg,'empty')
 }
}
async function run(q,fix=null){
 q=q.trim();if(!q||composing)return;
 const id=++seq;$('query').value=q;current=null;rows=[];state='busy';render();
 try{
  const res=await fetch('/search',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query:q,method:'evidence',destination:'TN',correction:fix})});
  if(!res.ok)throw Error();
  const body=await res.json();if(id!==seq)return;
  if(body.destination!=='TN')throw Error();
  current={q,fix,route:body.route,english:body.english,destination:'TN'};
  rows=body.hits.map(x=>({...x,...current})).filter(valid);
  $('correction').value=current.english;state='ready';
  try{sessionStorage.setItem(prefix+'last',JSON.stringify({q,fix}))}catch{}
 }catch{if(id!==seq)return;state='error';current=null;rows=[]}
 render()
}
for(const field of [$('query'),$('correction')]){
 field.addEventListener('compositionstart',()=>composing=true);
 field.addEventListener('compositionend',()=>composing=false);
 field.onkeydown=e=>{if(e.key==='Enter'&&(e.isComposing||composing||e.keyCode===229))e.preventDefault()};
}
$('form').onsubmit=e=>{e.preventDefault();if(!composing)run($('query').value)};
$('revise').onsubmit=e=>{e.preventDefault();if(current)run(current.q,$('correction').value)};
$('lang').onclick=()=>{ko=!ko;store('lang',ko?'ko':'en');labels();render()};
$('help').onclick=()=>$('info').showModal();$('close').onclick=()=>$('info').close();
window.addEventListener('hashchange',()=>{render();window.scrollTo(0,0)});
labels();render();
let last;try{last=JSON.parse(sessionStorage.getItem(prefix+'last'))}catch{}
if(validQuery(last))run(last.q,last.fix);
else if(page()==='discover')run(ko?'무선 센서 네트워크':'Wireless sensor networks')
})();
