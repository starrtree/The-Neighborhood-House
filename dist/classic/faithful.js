(() => {
  'use strict';
  const button=document.querySelector('.classic-menu'), nav=document.querySelector('.classic-nav');
  const setMenu=value=>{if(!button||!nav)return;button.setAttribute('aria-expanded',String(value));nav.classList.toggle('open',value)};
  button?.addEventListener('click',()=>setMenu(button.getAttribute('aria-expanded')!=='true'));
  nav?.querySelectorAll('.classic-expand').forEach(btn=>{
    const toggle=(state)=>{btn.setAttribute('aria-expanded',String(state));btn.nextElementSibling.hidden=!state};
    btn.addEventListener('click',()=>toggle(btn.getAttribute('aria-expanded')!=='true'));
    const li=btn.parentElement;
    li.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'&&innerWidth>1050)toggle(true)});
    li.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'&&innerWidth>1050&&!li.contains(document.activeElement))toggle(false)});
    li.addEventListener('focusout',e=>{if(!li.contains(e.relatedTarget)&&innerWidth>1050)toggle(false)});
  });
  document.addEventListener('keydown',e=>{
    if(e.key!=='Escape')return;
    const menus=[...(nav?.querySelectorAll('.classic-expand[aria-expanded=true]')||[])];
    if(menus.length){const b=menus.at(-1);b.click();b.focus()}
    else if(button?.getAttribute('aria-expanded')==='true'){setMenu(false);button.focus()}
  });
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  document.querySelectorAll('.classic-accordion').forEach(region=>{
    const track=region.querySelector('.classic-track'),items=[...track.querySelectorAll('.classic-panel')];
    const mobile=matchMedia('(max-width:767px)');
    const dock=region.querySelector('.classic-slide-controls'), buttons=[...dock.querySelectorAll('button')];
    if(!items.length)return;
    const status=document.createElement('span');status.className='nh-sr';status.setAttribute('aria-live','polite');
    const dots=document.createElement('span');dots.className='nh-panel-progress';dots.setAttribute('aria-hidden','true');
    const points=items.map(()=>dots.appendChild(document.createElement('i')));
    dock.insertBefore(status,buttons[1]);dock.insertBefore(dots,buttons[1]);
    let current=0,gesture=null,suppressClick=false,safeTimer=0;
    const relative=(i,k)=>((i-k+items.length)%items.length);
    const position=(i,k)=>{
      const next=relative(i,k);
      return next===0?0:next===1?1:next===items.length-1?-1:2;
    };
    const render=k=>{
      items.forEach((el,i)=>{
        const pos=position(i,k);
        el.dataset.stack=String(pos);
        el.classList.toggle('is-current',i===k);
        const wasFocused=el===document.activeElement;
        if(mobile.matches && pos===2 && !wasFocused){el.setAttribute('tabindex','-1');el.setAttribute('aria-hidden','true')}
        else{el.removeAttribute('tabindex');el.removeAttribute('aria-hidden')}
        points[i].classList.toggle('active',i===k);
      });
    };
    const select=(i,focus=false)=>{
      current=(i+items.length)%items.length;
      const text=items[current].querySelector('span').textContent;
      const line=(current+1)+' of '+items.length+': '+text;
      if(status.textContent!==line)status.textContent=line;
      render(current);
      if(focus){items[current].removeAttribute('tabindex');items[current].removeAttribute('aria-hidden');items[current].focus({preventScroll:true});render(current)}
    };
    track.dataset.deck='true';
    if (region.classList.contains('we-strip')) {
      items.forEach((card, index) => card.addEventListener('pointerenter', event => {
        if (event.pointerType === 'mouse' && !mobile.matches) render(index);
      }));
      track.addEventListener('pointerleave', () => render(current));
    }
    buttons.forEach(btn=>btn.addEventListener('click',()=>select(current+Number(btn.dataset.slide))));
    track.addEventListener('keydown',e=>{
      const i=items.indexOf(e.target.closest('.classic-panel'));if(i<0)return;
      const target={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:items.length-1}[e.key];
      if(target===undefined)return;
      e.preventDefault();select(target,true);
    });
    track.addEventListener('focusin',e=>{
      const i=items.indexOf(e.target.closest('.classic-panel'));if(i>=0&&i!==current)select(i);
    });
    track.addEventListener('pointerdown',e=>{
      if(!mobile.matches||!e.isPrimary||e.button!==0)return;
      gesture={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0,captured:false};suppressClick=false;
    });
    track.addEventListener('pointermove',e=>{
      if(!gesture||gesture.id!==e.pointerId)return;
      const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y;
      if(!gesture.captured){
        if(Math.abs(dy)>8&&Math.abs(dy)>Math.abs(dx)){gesture=null;return}
        if(Math.abs(dx)<9)return;
        gesture.captured=true;track.setPointerCapture(e.pointerId);track.classList.add('nh-dragging');suppressClick=true;
      }
      gesture.dx=dx;
      if(!reduced.matches)track.style.setProperty('--nh-drag',Math.max(-90,Math.min(dx,90))+'px');
    });
    const finish=e=>{
      if(!gesture||gesture.id!==e.pointerId)return;
      const threshold=Math.max(32,track.clientWidth*.13);
      const dx=gesture.dx;
      track.classList.remove('nh-dragging');track.style.removeProperty('--nh-drag');
      if(e.type==='pointerup'&&gesture.captured&&Math.abs(dx)>threshold)select(current+(dx<0?1:-1));
      gesture=null;clearTimeout(safeTimer);safeTimer=setTimeout(()=>{suppressClick=false},160);
    };
    track.addEventListener('pointerup',finish);
    track.addEventListener('pointercancel',finish);
    track.addEventListener('dragstart',e=>{if(mobile.matches)e.preventDefault()});
    track.addEventListener('click',e=>{
      if(suppressClick){e.preventDefault();return}
      const i=items.indexOf(e.target.closest('.classic-panel'));
      if(mobile.matches&&i>=0&&i!==current){e.preventDefault();select(i)}
    },true);
    mobile.addEventListener('change',()=>render(current));
    select(0);
  });
  if(!reduced.matches&&'IntersectionObserver' in window&&'animate' in Element.prototype){
    const headline=document.querySelector('.nh-story-head h1');
    if(headline){
      const words=headline.textContent.trim().split(/\s+/);
      // Keep the actual title as the accessible name and preserve natural wrapping.
      headline.setAttribute('aria-label',words.join(' '));headline.textContent='';
      words.forEach((word,i)=>{
        if(i)headline.append(' ');
        const w=document.createElement('span');w.className='nh-word';w.textContent=word;
        w.setAttribute('aria-hidden','true');w.style.setProperty('--nh-word',i);
        headline.append(w);
      });
      headline.closest('.nh-story-head').classList.add('nh-edit-motion');
    }
    const highlights=new IntersectionObserver(records=>records.forEach(({isIntersecting,target})=>{
      if(!isIntersecting)return;
      target.classList.remove('nh-read-pending');highlights.unobserve(target);
    }),{threshold:.25});
    const grouped=new Set();
    document.querySelectorAll('.nh-prose .nh-ink').forEach(mark=>{
      const parent=mark.closest('p,li');
      if(parent&&!grouped.has(parent)){grouped.add(parent);parent.classList.add('nh-read-pending');highlights.observe(parent)}
    });
    const reveal=new IntersectionObserver(entries=>entries.forEach(({isIntersecting,target})=>{
      if(!isIntersecting)return;
      reveal.unobserve(target);
      if(reduced.matches)return;
      target.animate([{opacity:.78,transform:'translateY(8px)'},{opacity:1,transform:'translateY(0)'}],
        {duration:460,easing:'cubic-bezier(.2,.8,.2,1)'});
    }),{threshold:.35});
    document.querySelectorAll('#main .av-special-heading-tag,#main .classic-directory-heading').forEach(el=>reveal.observe(el));
    const hero=document.querySelector('.classic-hero-photo');
    hero?.animate([{opacity:.86,transform:'translateX(7px)'},{opacity:1,transform:'translateX(0)'}],
      {duration:530,easing:'cubic-bezier(.2,.8,.2,1)'});
  }
  document.querySelectorAll('.we-advocacy-photos').forEach(gallery => {
    const track = gallery.querySelector('.we-photo-track');
    const controls = gallery.querySelector('.we-photo-controls');
    const photos = Array.from(track.children);
    const buttons = controls.querySelectorAll('button');
    let current = 0;
    const update = () => {
      const start = track.getBoundingClientRect().left;
      current = photos.reduce((nearest, photo, i) =>
        Math.abs(photo.getBoundingClientRect().left - start) <
        Math.abs(photos[nearest].getBoundingClientRect().left - start) ? i : nearest, 0);
      buttons[0].disabled = current === 0;
      buttons[1].disabled = current === photos.length - 1;
      controls.querySelector('span').textContent = (current + 1) + ' / ' + photos.length;
    };
    for (const btn of buttons) {
      btn.addEventListener('click', () => {
        const next = photos[current + Number(btn.dataset.step)];
        if (next) track.scrollBy({left: next.getBoundingClientRect().left - track.getBoundingClientRect().left,
          behavior: reduced.matches ? 'instant' : 'smooth'});
      });
    }
    track.addEventListener('scroll', update, {passive: true});
    controls.hidden = false;
    update();
  });
  document.querySelectorAll('.avia-slideshow').forEach(sl=>{
    const slides=[...sl.querySelectorAll(':scope > .avia-slideshow-inner > li')];if(!slides.length)return;
    let idx=0;
    const show=i=>{idx=(i+slides.length)%slides.length;slides.forEach((el,j)=>{el.hidden=j!==idx;el.classList.toggle('classic-active',j===idx)})};
    show(0);if(slides.length<2)return;
    sl.querySelectorAll('.next-slide,.prev-slide').forEach(control=>control.addEventListener('click',e=>{e.preventDefault();show(idx+(control.classList.contains('next-slide')?1:-1))}));
    sl.querySelectorAll('.avia-slideshow-dots a').forEach((a,i)=>a.addEventListener('click',e=>{e.preventDefault();show(i)}));
    let x=0,y=0;sl.addEventListener('touchstart',e=>{x=e.changedTouches[0].clientX;y=e.changedTouches[0].clientY},{passive:true});
    sl.addEventListener('touchend',e=>{const dx=e.changedTouches[0].clientX-x,dy=e.changedTouches[0].clientY-y;if(Math.abs(dx)>55&&Math.abs(dx)>Math.abs(dy)*1.2)show(idx+(dx<0?1:-1))},{passive:true});
  });
})();
