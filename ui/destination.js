// Remember only the current English workspace in this tab.
(() => {
 const input=document.getElementById('query'), key='synapse.tab.KR';
 if(!input)return;
 const remember=()=>{try{sessionStorage.setItem(key,JSON.stringify([input.value,document.getElementById('method').value,document.querySelector('#modes [aria-pressed=true]')?.dataset.mode]))}catch{}};
 document.querySelector('.destination a')?.addEventListener('click',remember);
})();
