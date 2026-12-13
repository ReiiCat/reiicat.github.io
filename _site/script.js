(() => {
  'use strict';

  const config = window.REIICAT_CONFIG || {};

  for (const link of document.querySelectorAll('[data-link]')) {
    try {
      const value = config.links?.[link.dataset.link];
      if (typeof value !== 'string' || !value.trim()) continue;
      const url = new URL(value.trim());
      if (url.protocol !== 'https:' || url.username || url.password) continue;
      link.href = url.href;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.removeAttribute('aria-disabled');
      link.removeAttribute('role');
      link.removeAttribute('tabindex');
    } catch {
      // Unconfigured destinations stay inactive, without placeholder links.
    }
  }

  const video = document.querySelector('.background-video');
  const source = config.backgroundVideo;
  if (!video || typeof source !== 'string' || !source.trim()) return;

  // Set muted before attaching the source for mobile autoplay policies.
  video.muted = true;
  video.defaultMuted = true;
  video.addEventListener('playing', () => video.classList.add('is-playing'));
  video.addEventListener('error', () => video.classList.remove('is-playing'));

  function playVideo() {
    if (!document.hidden) {
      video.play().catch(() => {
        // Keep the poster visible if the browser blocks initial playback.
      });
    }
  }

  video.src = source.trim();
  playVideo();

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) video.pause();
    else playVideo();
  });
  window.addEventListener('pageshow', playVideo);
  document.addEventListener('pointerdown', playVideo, { once: true, passive: true });
  document.addEventListener('keydown', playVideo, { once: true });
})();
