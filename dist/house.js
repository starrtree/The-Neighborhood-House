(() => {
  const toggle=document.querySelector('.nav-toggle'), nav=document.querySelector('.primary'), mq=matchMedia('(max-width:960px)');
  const sync=()=>{nav.hidden=mq.matches&&toggle.getAttribute('aria-expanded')!=='true'};
  toggle.addEventListener('click',()=>{toggle.setAttribute('aria-expanded',String(toggle.getAttribute('aria-expanded')!=='true'));sync()});mq.addEventListener('change',sync);sync();
  document.addEventListener('keydown',e=>{if(e.key!=='Escape')return;const opened=[...nav.querySelectorAll('details[open]')];if(opened.length){opened.at(-1).open=false;opened.at(-1).querySelector('summary').focus()}else if(mq.matches&&!nav.hidden){toggle.setAttribute('aria-expanded','false');sync();toggle.focus()}});
  nav.querySelectorAll('details').forEach(d=>d.addEventListener('toggle',()=>{if(d.open) for(const o of d.parentElement.parentElement.querySelectorAll(':scope > li > details[open]'))if(o!==d)o.open=false;}));
  document.addEventListener('pointerdown',e=>{if(!nav.contains(e.target))nav.querySelectorAll('details[open]').forEach(d=>d.open=false)});
  if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;
  const meter=document.querySelector('.meter');let frame;
  const progress=()=>{frame=null;let h=document.documentElement.scrollHeight-innerHeight;meter.style.transform='scaleX('+Math.min(1,Math.max(0,h>0?scrollY/h:0))+')'};
  addEventListener('scroll',()=>{if(!frame)frame=requestAnimationFrame(progress)},{passive:true});addEventListener('resize',progress);progress();
  if('IntersectionObserver' in window){document.body.classList.add('anim');const ob=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');ob.unobserve(e.target)}}),{threshold:.05});document.querySelectorAll('.reveal').forEach(el=>ob.observe(el))}
})();
