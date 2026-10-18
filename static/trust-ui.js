(() => {
  const cards = [...document.querySelectorAll('[data-notice-id]')];
  const search = document.getElementById('notice-search');
  if (!search) return;
  const category = document.getElementById('notice-category');
  const state = document.getElementById('notice-state');
  const savedOnly = document.getElementById('notice-saved');
  let saved = new Set(); let storageWarning=false;
  try { const value=JSON.parse(localStorage.getItem('nijvex-bookmarks-v1')||'[]'); if(Array.isArray(value)) saved=new Set(value.filter(x=>typeof x==='string')); } catch (_) {}
  const update = () => {
    const query=search.value.trim().toLowerCase(); let shown=0;
    cards.forEach(card=>{ const match=(!query || (card.textContent+' '+card.dataset.noticeId).toLowerCase().includes(query)) && (!category.value||card.dataset.category===category.value) && (!state.value||card.dataset.state===state.value) && (!savedOnly.checked||saved.has(card.dataset.noticeId)); card.hidden=!match; if(match)shown++; });
    document.getElementById('notice-count').textContent=`${shown} of ${cards.length} records${storageWarning ? ' · Browser storage unavailable; bookmarks last only for this page.' : ''}`;
    document.getElementById('notice-empty').hidden=shown!==0||cards.length===0;
    document.querySelectorAll('[data-bookmark]').forEach(button=>{const active=saved.has(button.dataset.bookmark);button.setAttribute('aria-pressed',String(active));button.textContent=active?'★ Saved':'☆ Save';});
  };
  document.querySelectorAll('[data-bookmark]').forEach(button=>button.addEventListener('click',()=>{const id=button.dataset.bookmark;saved.has(id)?saved.delete(id):saved.add(id);try{localStorage.setItem('nijvex-bookmarks-v1',JSON.stringify([...saved]));}catch(_){storageWarning=true;}update();}));
  [search,category,state,savedOnly].forEach(control=>control.addEventListener('input',update));
  document.getElementById('notice-reset').addEventListener('click',()=>{search.value='';category.value='';state.value='';savedOnly.checked=false;update();search.focus();});
  update();
})();
