// Smooth mouse-wheel scrolling: each wheel notch glides the page instead of jumping. CSS scroll-behavior only smooths
// jumps (links, scrollTo), never the wheel, so this eases the wheel itself. It stays off for "reduce motion", touch
// screens, zooming (Ctrl+wheel), sideways scrolling, and anything inside a box that scrolls on its own.

const EASE = 10; // higher settles faster; about 0.3 s to settle at 10
let glide = null; // a page's own easing for parts of it: (scrollY) => ease, or null for EASE

// Let a page glide more slowly through part of itself (the landing page's descent). Pass null to go back to EASE.
export function setScrollGlide(fn) { glide = fn; }

function scrollsItself(el, dy) {
  for (; el && el !== document.body && el !== document.documentElement; el = el.parentElement) {
    const { overflowY } = getComputedStyle(el);
    if (!/(auto|scroll)/.test(overflowY) || el.scrollHeight <= el.clientHeight) continue;
    if (dy < 0 ? el.scrollTop > 0 : el.scrollTop + el.clientHeight < el.scrollHeight - 1) return true;
  }
  return false;
}

export function startSmoothScroll() {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  if (!matchMedia("(pointer: fine)").matches) return;

  let target = 0;
  let last = 0; // where this script last put the page
  let frame = 0;
  let then = 0;

  const maxScroll = () => document.documentElement.scrollHeight - innerHeight;
  const stop = () => { cancelAnimationFrame(frame); frame = 0; };

  function step(now) {
    // Something else moved the page (keyboard, scrollbar, a new page): let it win.
    if (Math.abs(scrollY - last) > 2) { stop(); return; }
    const dt = Math.min((now - (then || now)) / 1000, 0.05);
    then = now;
    const distance = target - scrollY;
    // At least a pixel per frame: smaller steps round back to the same pixel and the glide would never arrive.
    const eased = distance * (1 - Math.exp(-(glide?.(scrollY) ?? EASE) * dt));
    const next = Math.abs(distance) <= 1 ? target : scrollY + Math.sign(distance) * Math.max(1, Math.abs(eased));
    window.scrollTo({ top: next, behavior: "instant" });
    last = scrollY;
    // Arrived, or the page can't go that far (it got shorter, or hit an end).
    if (next === target || Math.abs(last - next) > 1) { stop(); return; }
    frame = requestAnimationFrame(step);
  }

  window.addEventListener("wheel", (e) => {
    if (reduce.matches || e.ctrlKey || e.defaultPrevented || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
    if (scrollsItself(e.target, e.deltaY)) return;
    const unit = e.deltaMode === 1 ? 40 : e.deltaMode === 2 ? innerHeight : 1;
    e.preventDefault();
    if (!frame) { target = scrollY; last = scrollY; then = 0; }
    target = Math.max(0, Math.min(maxScroll(), target + e.deltaY * unit));
    if (!frame) frame = requestAnimationFrame(step);
  }, { passive: false });

  window.addEventListener("hashchange", stop);
}
