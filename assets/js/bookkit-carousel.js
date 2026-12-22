/* BookKit review carousel enhancement.
   Adds previous/next controls, a position indicator and keyboard support to
   the static, natively scrollable track. It never advances on its own. */

(function () {
  'use strict';

  function toArray(list) {
    return Array.prototype.slice.call(list);
  }

  function init(root) {
    if (root.getAttribute('data-bookkit-carousel-ready') === 'true') {
      return;
    }
    root.setAttribute('data-bookkit-carousel-ready', 'true');

    var track = root.querySelector('[data-bookkit-carousel-track]');
    if (!track) {
      return;
    }

    var slides = toArray(track.children);
    var previous = root.querySelector('[data-bookkit-carousel-prev]');
    var next = root.querySelector('[data-bookkit-carousel-next]');
    var position = root.querySelector('[data-bookkit-carousel-position]');
    var template = position ? position.getAttribute('data-template') : '';
    var frame = null;
    var lastIndex = -1;

    function reduceMotion() {
      return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    }

    function step() {
      if (slides.length > 1) {
        return slides[1].offsetLeft - slides[0].offsetLeft;
      }
      return track.clientWidth || 1;
    }

    function currentIndex() {
      var size = step();
      if (!size) {
        return 0;
      }
      return Math.max(0, Math.min(slides.length - 1, Math.round(track.scrollLeft / size)));
    }

    function sync() {
      var index = currentIndex();
      if (previous) {
        previous.disabled = index === 0;
      }
      if (next) {
        next.disabled = index === slides.length - 1;
      }
      if (position) {
        var label = template || '{current} of {total}';
        var text = label
          .replace('{current}', String(index + 1))
          .replace('{total}', String(slides.length));
        if (index !== lastIndex && position.textContent !== text) {
          position.textContent = text;
        }
      }
      lastIndex = index;
      slides.forEach(function (slide, slideIndex) {
        if (slideIndex === index) {
          slide.setAttribute('aria-current', 'true');
        } else {
          slide.removeAttribute('aria-current');
        }
      });
    }

    function goTo(index) {
      var target = Math.max(0, Math.min(slides.length - 1, index));
      var left = slides[target].offsetLeft - slides[0].offsetLeft;
      track.scrollTo({ left: left, behavior: reduceMotion() ? 'auto' : 'smooth' });
    }

    if (previous) {
      previous.addEventListener('click', function () {
        goTo(currentIndex() - 1);
      });
    }
    if (next) {
      next.addEventListener('click', function () {
        goTo(currentIndex() + 1);
      });
    }

    track.addEventListener('scroll', function () {
      if (frame) {
        window.cancelAnimationFrame(frame);
      }
      frame = window.requestAnimationFrame(sync);
    }, { passive: true });

    root.addEventListener('keydown', function (event) {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) {
        return;
      }
      var tag = (event.target.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') {
        return;
      }
      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        goTo(currentIndex() - 1);
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        goTo(currentIndex() + 1);
      } else if (event.key === 'Home') {
        event.preventDefault();
        goTo(0);
      } else if (event.key === 'End') {
        event.preventDefault();
        goTo(slides.length - 1);
      }
    });

    window.addEventListener('resize', sync, { passive: true });

    root.classList.add('is-enhanced');
    sync();
  }

  function boot() {
    document.querySelectorAll('[data-bookkit-carousel]').forEach(init);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
