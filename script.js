(() => {
  'use strict';
  document.documentElement.classList.add('js');

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));
  const smoothstep = (start, end, value) => {
    const t = clamp((value - start) / (end - start));
    return t * t * (3 - 2 * t);
  };
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let manuallyPaused = false;
  try { manuallyPaused = localStorage.getItem('reiicat-motion-paused') === 'true'; } catch { /* Storage is optional. */ }
  const motionPaused = () => manuallyPaused || reducedMotion.matches;
  const hero = $('#hero');
  const stage = $('.hero-stage');
  const scene = $('#scene');
  const heroCopy = $('.hero-copy');
  const caption = $('#sceneCaption');
  const progressBar = $('#sceneProgress');
  const nav = $('#nav');
  const toggle = $('#menuToggle');
  let heroTop = 0;
  let heroDistance = 1;
  let framePending = false;
  let lastCaption = '';

  // Fixed, reusable particles: no growing DOM, intervals, or work on every frame.
  for (let i = 0; i < 13; i++) {
    const particle = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    particle.setAttribute('viewBox', '0 0 24 24');
    particle.setAttribute('class', 'heart-particle');
    particle.style.setProperty('--size', `${12 + (i * 7) % 18}px`);
    particle.style.setProperty('--duration', `${3.2 + (i % 5) * 0.35}s`);
    particle.style.setProperty('--delay', `${-i * 0.39}s`);
    particle.style.setProperty('--drift', `${((i * 47) % 170) - 85}px`);
    particle.style.setProperty('--turn', `${((i * 31) % 70) - 35}deg`);
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', '#heart');
    particle.append(use);
    $('#hearts').append(particle);
  }

  function measureHero() {
    heroTop = hero.getBoundingClientRect().top + window.scrollY;
    heroDistance = Math.max(1, hero.offsetHeight - stage.offsetHeight);
    requestFrame();
  }

  function renderScroll() {
    framePending = false;
    nav.classList.toggle('scrolled', window.scrollY > 24);
    if (motionPaused()) return;
    const p = clamp((window.scrollY - heroTop) / heroDistance);
    const approach = smoothstep(0.13, 0.46, p);
    const kiss = smoothstep(0.43, 0.55, p);
    scene.style.setProperty('--approach', approach.toFixed(4));
    scene.style.setProperty('--kiss', kiss.toFixed(4));
    scene.style.setProperty('--original', (1 - smoothstep(0.06, 0.18, p)).toFixed(4));
    scene.style.transform = `translateX(-50%) translateY(${-p * 20}px) scale(${1 + p * 0.065})`;
    heroCopy.style.transform = `translateY(${-p * 100}px)`;
    heroCopy.style.opacity = String(1 - smoothstep(0.1, 0.42, p) * 0.88);
    progressBar.style.width = `${p * 100}%`;
    stage.classList.toggle('kissing', p >= 0.49 && p < 1 && !document.hidden);
    const nextCaption = p < 0.3 ? 'scroll a little. feel a little.' : p < 0.52 ? 'some things are worth getting closer for.' : 'one little kiss. a whole lot of love.';
    if (nextCaption !== lastCaption) {
      caption.textContent = nextCaption;
      lastCaption = nextCaption;
    }
  }

  function requestFrame() {
    if (!framePending) {
      framePending = true;
      requestAnimationFrame(renderScroll);
    }
  }

  function updateMotionControl() {
    document.documentElement.classList.toggle('motion-paused', motionPaused());
    $('#motionToggle').setAttribute('aria-pressed', String(motionPaused()));
    $('#motionToggle').disabled = reducedMotion.matches;
    $('#motionLabel').textContent = reducedMotion.matches ? 'reduced motion' : manuallyPaused ? 'resume motion' : 'pause motion';
    $('.motion-symbol').textContent = motionPaused() ? '▷' : 'Ⅱ';
    if (reducedMotion.matches) stage.classList.remove('kissing');
    measureHero();
  }

  $('#motionToggle').addEventListener('click', () => {
    manuallyPaused = !manuallyPaused;
    try { localStorage.setItem('reiicat-motion-paused', String(manuallyPaused)); } catch { /* Storage is optional. */ }
    updateMotionControl();
  });
  reducedMotion.addEventListener('change', updateMotionControl);
  window.addEventListener('scroll', requestFrame, { passive: true });
  window.addEventListener('resize', measureHero, { passive: true });
  document.addEventListener('visibilitychange', () => {
    stage.classList.toggle('kissing', !document.hidden && !motionPaused() && clamp((window.scrollY - heroTop) / heroDistance) >= 0.49 && window.scrollY < heroTop + heroDistance);
  });
  document.fonts.ready.then(measureHero);
  window.addEventListener('load', measureHero, { once: true });

  // The cue plays the important moment; the skip link still bypasses the scene.
  $('#scrollCue').addEventListener('click', (event) => {
    if (reducedMotion.matches) return;
    event.preventDefault();
    const p = clamp((window.scrollY - heroTop) / heroDistance);
    window.scrollTo({ top: p < 0.53 ? heroTop + heroDistance * 0.66 : $('#about').offsetTop - 75, behavior: motionPaused() ? 'instant' : 'smooth' });
  });
  $('#replayKiss').addEventListener('click', () => {
    if (reducedMotion.matches) {
      openArtwork('assets/kiss.png', 'One little kiss. A whole lot of love.');
      return;
    }
    if (manuallyPaused) { manuallyPaused = false; updateMotionControl(); }
    window.scrollTo({ top: heroTop + heroDistance * 0.65, behavior: 'instant' });
    requestFrame();
  });

  function closeMenu(restoreFocus = false) {
    nav.classList.remove('open');
    toggle.setAttribute('aria-expanded', 'false');
    toggle.setAttribute('aria-label', 'Open navigation');
    if (restoreFocus) toggle.focus();
  }
  toggle.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  });
  $$('#navLinks a').forEach(link => link.addEventListener('click', () => closeMenu()));
  document.addEventListener('click', event => { if (!nav.contains(event.target)) closeMenu(); });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && nav.classList.contains('open')) closeMenu(true); });
  window.matchMedia('(min-width: 801px)').addEventListener('change', event => { if (event.matches) closeMenu(); });

  if ('IntersectionObserver' in window) {
    const revealObserver = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('in-view');
          revealObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08 });
    $$('.reveal').forEach(element => revealObserver.observe(element));
    const navObserver = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) $$('#navLinks a').forEach(link => link.classList.toggle('active', link.hash === `#${entry.target.id}`));
      });
    }, { rootMargin: '-15% 0px -55% 0px', threshold: 0 });
    $$('main section[id]:not(#hero)').forEach(element => navObserver.observe(element));
  } else {
    $$('.reveal').forEach(element => element.classList.add('in-view'));
  }

  const collectible = $('#collectible');
  if (window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
    collectible.addEventListener('pointermove', event => {
      if (motionPaused()) return;
      const rect = collectible.getBoundingClientRect();
      const x = (event.clientX - rect.left) / rect.width - 0.5;
      const y = (event.clientY - rect.top) / rect.height - 0.5;
      collectible.style.transform = `perspective(900px) rotateY(${x * 13}deg) rotateX(${-y * 13}deg) rotate(2deg)`;
    });
    collectible.addEventListener('pointerleave', () => { collectible.style.transform = ''; });
  }

  let toastTimer;
  function toast(message) {
    clearTimeout(toastTimer);
    $('#toast').textContent = message;
    $('#toast').classList.add('visible');
    toastTimer = setTimeout(() => $('#toast').classList.remove('visible'), 3500);
  }

  // Configuration never injects HTML, guesses an address, or invents a social account.
  const config = window.REIICAT_CONFIG || {};
  const contract = typeof config.contract === 'string' ? config.contract.trim() : '';
  if (contract) {
    $('[data-contract]').textContent = contract;
    $('[data-contract]').classList.add('confirmed');
    $('#copyContract').disabled = false;
    $('#copyContract').setAttribute('aria-label', `Copy Reiicat contract address ${contract}`);
    $('#copyLabel').textContent = 'COPY ADDRESS';
  }
  for (const field of ['network', 'supply']) {
    if (typeof config[field] === 'string' && config[field].trim()) $(`[data-${field}]`).textContent = config[field];
  }
  function officialSocial(value, kind) {
    try {
      const url = new URL(value);
      const hosts = kind === 'x' ? ['x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'] : ['t.me', 'telegram.me'];
      return url.protocol === 'https:' && hosts.includes(url.hostname) && url.pathname.length > 1 && !url.username && !url.password ? url.href : null;
    } catch { return null; }
  }
  $$('[data-social]').forEach(link => {
    const kind = link.dataset.social;
    const url = officialSocial(config.socials?.[kind], kind);
    if (url) {
      link.href = url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.removeAttribute('aria-disabled');
      $('span', link).textContent = kind === 'x' ? 'Join us on X' : 'Join our Telegram';
    } else {
      link.addEventListener('click', event => {
        event.preventDefault();
        toast('Our official channels will be announced here. Stay cozy.');
      });
    }
  });
  $('#copyContract').addEventListener('click', async () => {
    if (!contract) return;
    try {
      await navigator.clipboard.writeText(contract);
      toast('Contract address copied. With love.');
      $('#copyLabel').textContent = 'COPIED!';
      setTimeout(() => { $('#copyLabel').textContent = 'COPY ADDRESS'; }, 2200);
    } catch {
      const range = document.createRange();
      range.selectNodeContents($('[data-contract]'));
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      toast('Address selected. Use your device’s Copy command.');
    }
  });

  const gallery = $('#gallery');
  function moveGallery(direction) {
    const item = $('.moment', gallery);
    const step = item.getBoundingClientRect().width + parseFloat(getComputedStyle(gallery).columnGap);
    const max = gallery.scrollWidth - gallery.clientWidth;
    let target = gallery.scrollLeft + step * direction;
    if (direction > 0 && gallery.scrollLeft >= max - 3) target = 0;
    if (direction < 0 && gallery.scrollLeft <= 3) target = max;
    gallery.scrollTo({ left: clamp(target, 0, max), behavior: motionPaused() ? 'instant' : 'smooth' });
  }
  $('#galleryPrev').addEventListener('click', () => moveGallery(-1));
  $('#galleryNext').addEventListener('click', () => moveGallery(1));
  gallery.addEventListener('keydown', event => {
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      event.preventDefault();
      moveGallery(event.key === 'ArrowRight' ? 1 : -1);
    }
  });

  let artworkTrigger = null;
  function openArtwork(source, description, trigger = document.activeElement) {
    artworkTrigger = trigger;
    $('#lightboxImage').src = source;
    $('#lightboxImage').alt = description;
    $('#lightboxCaption').textContent = description;
    $('#lightbox').showModal();
    document.body.style.overflow = 'hidden';
  }
  $$('.moment').forEach(button => button.addEventListener('click', () => openArtwork(button.dataset.art, button.dataset.caption, button)));
  $('#closeLightbox').addEventListener('click', () => $('#lightbox').close());
  $('#lightbox').addEventListener('click', event => {
    if (event.target !== $('#lightbox')) return;
    const box = event.target.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) $('#lightbox').close();
  });
  $('#lightbox').addEventListener('close', () => {
    document.body.style.overflow = '';
    if (artworkTrigger instanceof HTMLElement) artworkTrigger.focus({ preventScroll: true });
  });
  $('#year').textContent = new Date().getFullYear();
  updateMotionControl();
})();
