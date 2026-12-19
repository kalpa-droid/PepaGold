(function () {
  'use strict';
  const rm = window.matchMedia('(prefers-reduced-motion: reduce)');
  const sticky = document.querySelector('.slot-sticky-cta');
  const hero = document.querySelector('.slot-hero');
  const footer = document.querySelector('footer');
  let pastHero = false;
  let atFooter = false;
  const hide = () => { sticky.style.transform = 'translateY(100%)'; sticky.style.pointerEvents = 'none'; sticky.style.visibility = 'hidden'; };
  const show = () => { sticky.style.transform = 'none'; sticky.style.pointerEvents = 'auto'; sticky.style.visibility = 'visible'; };
  const syncSticky = () => { if (!pastHero || atFooter) hide(); else show(); };
  if (sticky && hero) {
    const obsHero = new IntersectionObserver((entries) => { entries.forEach((e) => { if (!e.isIntersecting && e.boundingClientRect.top < 0) pastHero = true; else if (e.isIntersecting && e.boundingClientRect.top >= 0) pastHero = false; syncSticky(); }); }, { threshold: 0 });
    obsHero.observe(hero);
    const obsFoot = new IntersectionObserver((entries) => { entries.forEach((e) => { atFooter = e.isIntersecting; syncSticky(); }); }, { threshold: 0.1 });
    obsFoot.observe(footer);
    hide();
  }
  if (!rm.matches && window.gsap && window.ScrollTrigger) {
    window.gsap.registerPlugin(window.ScrollTrigger);
    const heroEls = document.querySelectorAll('.slot-hero .mockup-frame, .slot-hero .checkout-card');
    if (heroEls.length) { window.gsap.from(heroEls, { y: 14, opacity: 0, duration: 0.55, stagger: 0.08, ease: 'power2.out', clearProps: 'all' }); }
    document.querySelectorAll('.bento-card, .a4-hoja').forEach((el) => { window.gsap.from(el, { y: 14, opacity: 0, duration: 0.55, ease: 'power2.out', clearProps: 'all', scrollTrigger: { trigger: el, start: 'top 88%', once: true } }); });
  }
  if (!rm.matches && window.matchMedia('(pointer: fine)').matches && window.Lenis && window.gsap && window.ScrollTrigger) {
    const lenis = new window.Lenis({ lerp: 0.1, smoothWheel: true });
    lenis.on('scroll', window.ScrollTrigger.update);
    window.gsap.ticker.add((t) => lenis.raf(t * 1000));
    window.gsap.ticker.lagSmoothing(0);
  }
})();
