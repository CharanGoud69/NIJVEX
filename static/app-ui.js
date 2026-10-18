/* NIJVEX presentation-only interactions. No backend or verification logic changes. */
document.addEventListener('DOMContentLoaded', () => {
  const toggle = document.querySelector('.menu-toggle');
  const nav = document.getElementById('site-navigation');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const expanded = toggle.getAttribute('aria-expanded') === 'true';
      toggle.setAttribute('aria-expanded', String(!expanded));
      nav.classList.toggle('nav-open', !expanded);
    });
    nav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
      nav.classList.remove('nav-open');
      toggle.setAttribute('aria-expanded', 'false');
    }));
  }
  document.querySelectorAll('input[type="file"]').forEach(input => {
    input.addEventListener('change', () => {
      const label = input.closest('.upload-zone');
      if (label) label.classList.toggle('selected-file', Boolean(input.files?.length));
    });
  });
});

/* NIJVEX cinematic presentation layer — no API calls, data access or form changes. */
(() => {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const coarse = window.matchMedia('(pointer: coarse)');
  document.documentElement.classList.add('has-js');
  function setup() {
    if ('IntersectionObserver' in window && !reduced.matches) {
      const sections = Array.from(document.querySelectorAll('[data-reveal]'));
      const observer = new IntersectionObserver(entries => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.remove('will-reveal');
            entry.target.classList.add('revealed');
            observer.unobserve(entry.target);
          }
        }
      }, { threshold: .12, rootMargin: '0px 0px -35px 0px' });
      sections.forEach(section => {
        if (section.getBoundingClientRect().top > innerHeight * .90) section.classList.add('will-reveal');
        observer.observe(section);
      });
    }
    const hero = document.querySelector('.cinematic-hero');
    if (!hero || reduced.matches) return;
    const visual = hero.querySelector('.hero-visual');
    let mouseFrame = 0, px = 0, py = 0;
    if (!coarse.matches && visual) {
      hero.addEventListener('pointermove', e => {
        const r=hero.getBoundingClientRect();
        px=((e.clientX-r.left)/r.width-.5)*19;
        py=((e.clientY-r.top)/r.height-.5)*13;
        if (mouseFrame) return;
        mouseFrame=requestAnimationFrame(() => {
          visual.style.setProperty('--depth-x', px.toFixed(2)+'px');
          visual.style.setProperty('--depth-y', py.toFixed(2)+'px');
          mouseFrame=0;
        });
      },{passive:true});
      hero.addEventListener('pointerleave', () => {
        visual.style.setProperty('--depth-x','0px');
        visual.style.setProperty('--depth-y','0px');
      });
    }
    const canvas=hero.querySelector('.cinema-particles');
    if (!canvas) return;
    const ctx=canvas.getContext('2d', {alpha:true});
    if (!ctx) return;
    let particles=[],active=true,frame=0,last=0,ww=0,hh=0,dpr=1;
    const rand=(min,max)=>Math.random()*(max-min)+min;
    function resize(){
      const r=hero.getBoundingClientRect();
      ww=Math.round(r.width);hh=Math.round(r.height);
      dpr=Math.min(window.devicePixelRatio||1,1.5);
      canvas.width=Math.round(ww*dpr);canvas.height=Math.round(hh*dpr);
      ctx.setTransform(dpr,0,0,dpr,0,0);
      const density=coarse.matches?22:48;
      particles=Array.from({length:density},()=>({x:rand(ww*.15,ww),y:rand(0,hh),r:rand(.5,1.75),alpha:rand(.10,.50),velocity:rand(.10,.38),phase:rand(0,6.3)}));
    }
    function animate(now){
      if (!active) return;
      frame=requestAnimationFrame(animate);
      if (now-last<32) return; // ~30fps caps energy use
      const dt=Math.min(2.4,(now-last)/33||1);last=now;
      ctx.clearRect(0,0,ww,hh);
      for (const p of particles){
        p.y-=p.velocity*dt;
        if (p.y < -5){p.y=hh+4;p.x=rand(ww*.15,ww)}
        const a=p.alpha*(.78+.22*Math.sin(now*.0013+p.phase));
        ctx.fillStyle=`rgba(142,242,225,${a})`;
        ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);ctx.fill();
      }
    }
    const visibility=()=>{
      active=!document.hidden&&!reduced.matches;
      if (!active){cancelAnimationFrame(frame);ctx.clearRect(0,0,ww,hh)}
      else {last=0;cancelAnimationFrame(frame);frame=requestAnimationFrame(animate)}
    };
    let sizeDelay=0;
    window.addEventListener('resize',()=>{clearTimeout(sizeDelay);sizeDelay=setTimeout(resize,180)},{passive:true});
    document.addEventListener('visibilitychange',visibility);
    reduced.addEventListener?.('change',visibility);
    resize();visibility();
  }
  if (document.readyState==='loading') document.addEventListener('DOMContentLoaded',setup);
  else setup();
})();


/* NIJVEX Admin v4: client-side queue filters only; payment decisions still use Flask. */
document.addEventListener('DOMContentLoaded', () => {
  const queue = document.getElementById('queue-entries');
  const search = document.getElementById('queue-search');
  const controls = document.querySelectorAll('[data-queue-filter]');
  const count = document.getElementById('queue-visible-count');
  const empty = document.getElementById('queue-filter-empty');
  const clear = document.getElementById('queue-clear');
  if (!queue || !search || !controls.length) return;
  const cards = Array.from(queue.querySelectorAll('.review-card[data-queue-status]'));
  let filter = 'all';
  function update() {
    const q = search.value.trim().toLocaleLowerCase();
    let visible = 0;
    for (const card of cards) {
      const statusMatches = filter === 'all' || card.dataset.queueStatus === filter;
      const textMatches = !q || (card.dataset.queueSearch || '').includes(q);
      const show = statusMatches && textMatches;
      card.hidden = !show;
      if (show) visible++;
    }
    if (count) count.textContent = `Showing ${visible} of ${cards.length} requests`;
    if (empty) empty.hidden = visible !== 0;
    for (const button of controls) {
      const active = button.dataset.queueFilter === filter;
      button.classList.toggle('is-active', active);
      button.setAttribute('aria-pressed', String(active));
    }
  }
  for (const button of controls) {
    button.addEventListener('click', () => {
      filter = button.dataset.queueFilter;
      update();
    });
  }
  search.addEventListener('input', update);
  if (clear) clear.addEventListener('click', () => {
    filter = 'all';
    search.value = '';
    update();
    search.focus();
  });
  update();
});
