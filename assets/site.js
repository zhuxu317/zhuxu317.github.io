(()=>{
 const one=(s)=>document.querySelector(s),all=(s)=>Array.from(document.querySelectorAll(s));
 const clean=(s)=>s.toLowerCase().normalize('NFKC').replace(/[^a-z0-9\u4e00-\u9fff]+/g,'');
 const input=one('#search'),topic=one('#topic'),type=one('#type');
 const entries=all('.entry').map(row=>[row,clean(row.textContent+' '+row.dataset.more)]);
 function filter(){
   const query=clean(input.value);
   let count=0;
   for (const [row,key] of entries){
     row.hidden=!!((topic.value && topic.value!==row.dataset.topic)||(type.value && type.value!==row.dataset.type)||!key.includes(query));
     if(!row.hidden) count++;
   }
   for(const year of all('.year'))year.hidden=!year.querySelector('.entry:not([hidden])');
   one('#count').textContent=count+(count===1?' work':' works');
   one('.nohits').hidden=count>0;
   one('#clear').hidden=!(input.value||topic.value||type.value);
 }
 function reset(topicId=''){input.value='';type.value='';topic.value=topicId;filter()}
 if(input){
   const toggle=one('#toggle'), controls=one('#filters');
   toggle.hidden=false;
   toggle.onclick=()=>{
     controls.hidden=!controls.hidden;
     toggle.setAttribute('aria-expanded',String(!controls.hidden));
     toggle.textContent=controls.hidden?'Search & filter':'Close search';
     if(controls.hidden)reset();else input.focus({preventScroll:true});
   };
   for(const field of [input,topic,type])field.addEventListener('input',filter);
   one('#clear').onclick=()=>reset();

   for(const a of all('nav a[href="#publications"]'))a.onclick=()=>reset();
   window.addEventListener('pageshow',()=>{if(controls.hidden)reset();else filter()});filter();
 }
 for(const button of all('.copy')){
   button.hidden=false;
   button.onclick=async()=>{
     const code=button.closest('.codebox').querySelector('code');
     let ok=false;
     try {await navigator.clipboard.writeText(code.textContent);ok=true}
     catch{
       const range=document.createRange(),selection=getSelection();
       range.selectNodeContents(code);selection.removeAllRanges();selection.addRange(range);
       try{ok=document.execCommand('copy')}catch{}
       if(ok)selection.removeAllRanges();
     }
     if(!button.dataset.origin)button.dataset.origin=button.innerHTML;
     button.textContent=ok?'Copied':'Text selected';
     setTimeout(()=>button.innerHTML=button.dataset.origin,1800);
   }
 }
 const portable=document.body.classList.contains('portable');
 const original=document.title;
 function route(){
    const anchor=document.getElementById(location.hash.slice(1));
    let paper=anchor?.closest('.paper');
    if(portable){
       for(const el of all('.paper, #home'))el.hidden=el!==(paper||one('#home'));
       document.title=paper?paper.querySelector('h1').textContent+' | Xu Zhu':original;
       one('.skip').href=paper?'#'+paper.id:'#overview';
       one('footer .right').href=paper?'#'+paper.id:'#top';
       if(anchor)requestAnimationFrame(()=>{
         if(anchor===paper||anchor.id==='overview'||anchor.id==='top')window.scrollTo(0,0);
         else anchor.scrollIntoView({block:'start'});
       });
    }
 }
 window.addEventListener('hashchange',route);
 route();
})();
