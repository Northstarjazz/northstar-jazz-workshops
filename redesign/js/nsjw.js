/* North Star Jazz Workshops - shared behaviour.
   Two jobs: the mobile nav, and one-time scroll reveals.
   Everything degrades to a plain, fully visible page without JS. */
(function () {
  'use strict';

  /* ---------- mobile nav ---------- */
  var nav = document.querySelector('nav');
  var toggle = nav && nav.querySelector('.nav-toggle');
  if (nav && toggle) {
    var panel = nav.querySelector('.navlinks');
    var setOpen = function (open) {
      nav.classList.toggle('open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    };
    toggle.addEventListener('click', function () {
      setOpen(!nav.classList.contains('open'));
    });
    if (panel) {
      panel.addEventListener('click', function (e) {
        if (e.target.tagName === 'A') setOpen(false);
      });
    }
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('open')) {
        setOpen(false);
        toggle.focus();
      }
    });
    document.addEventListener('click', function (e) {
      if (nav.classList.contains('open') && !nav.contains(e.target)) setOpen(false);
    });
    // a resize back to desktop should not leave the panel stuck open
    addEventListener('resize', function () {
      if (innerWidth > 900 && nav.classList.contains('open')) setOpen(false);
    }, { passive: true });
  }

  /* ---------- instrument filter (private lessons) ----------
     Progressive: without JS every card is simply visible and the chips
     never render as interactive, which is the correct fallback. */
  var chipBar = document.querySelector('.chips');
  if (chipBar) {
    var cards = [].slice.call(document.querySelectorAll('.inst'));
    chipBar.addEventListener('click', function (e) {
      var chip = e.target.closest('.chip');
      if (!chip) return;
      var want = chip.getAttribute('data-filter');
      chipBar.querySelectorAll('.chip').forEach(function (c) {
        c.setAttribute('aria-pressed', c === chip ? 'true' : 'false');
      });
      cards.forEach(function (card) {
        var has = (card.getAttribute('data-inst') || '').split(/\s+/);
        card.hidden = !(want === 'all' || has.indexOf(want) > -1);
      });
    });
  }

  /* ---------- scroll reveals ---------- */
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (!('IntersectionObserver' in window)) return;

  var groups = [
    ['.hero-copy > *', 85], ['.chero-copy > *', 85],
    ['.sec .wrap > *', 80], ['.sec-tight .wrap > *', 80], ['.sec-tight .split > *', 100],
    ['.band-head > div > *', 90], ['.prog-grid > div > *', 80],
    ['.quote-grid > *', 110], ['.artist', 110], ['.gallery > *', 120],
    ['.dcard', 70], ['.srow', 35], ['.tgrid > *', 110], ['.plan > *', 110],
    ['.p-grid > *', 85], ['.sgrid > *', 90],
    ['.enroll .box > *', 70], ['.cta .inner > *', 80], ['.cta-clinic .inner > *', 70],
    ['.foot-grid > *', 90]
  ];
  /* Only ever hide what starts BELOW the fold.
     Anything already on screen is left alone: there is nothing to animate
     into, and hiding it means a visitor stares at an empty hero if the
     observer is slow or never fires. Caught exactly that in the preview,
     where the callback never ran and the whole hero stayed at opacity 0. */
  var fold = window.innerHeight || 800;
  function belowFold(el) {
    var r = el.getBoundingClientRect();
    return r.top > fold * 0.92;
  }

  var hidden = [];
  function arm(el, cls, delay) {
    if (!belowFold(el)) return;
    el.classList.add(cls);
    el.style.transitionDelay = delay + 'ms';
    hidden.push(el);
  }
  groups.forEach(function (g) {
    document.querySelectorAll(g[0]).forEach(function (el, i) {
      arm(el, 'rv', i * g[1]);
    });
  });
  document.querySelectorAll('.ev').forEach(function (el, i) {
    arm(el, 'rv-fade', i * 120);
  });
  if (!hidden.length) return;

  function reveal(el) {
    el.classList.add('is-in');
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { reveal(e.target); io.unobserve(e.target); }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  hidden.forEach(function (el) { io.observe(el); });

  /* Failsafe: if the observer has not reported anything after three seconds,
     show everything. A missed animation is a cosmetic loss; a permanently
     invisible page is not. */
  setTimeout(function () {
    hidden.forEach(function (el) {
      if (!el.classList.contains('is-in')) {
        el.style.transitionDelay = '0ms';
        reveal(el);
      }
    });
  }, 3000);
})();
