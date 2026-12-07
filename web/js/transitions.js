// Page and step transitions, using the browser's View Transitions API (Chrome, Edge, Safari 18+, Firefox 144+):
// the browser snapshots the old page, runs `update`, then animates between the two (css/transitions.css styles each
// kind). Browsers without it fade the new content in. "Reduce motion" turns both off.
//
// Kinds: "page" (fade and rise), "pathway" (a landing-page pathway card grows into the next page's header),
// "lesson" (a lesson slides up), "step-forward" / "step-back" (lesson steps slide sideways).

const reduce = matchMedia("(prefers-reduced-motion: reduce)");
const html = document.documentElement;
let running = null;

// Runs `update` (which may be async) inside a transition of `kind`. Resolves when the animation has finished.
export function transition(update, kind = "page") {
  if (!kind || reduce.matches) return Promise.resolve(update()).then(() => {});

  if (!document.startViewTransition) {
    return Promise.resolve(update()).then(() => {
      const main = document.getElementById("qp-main");
      main.classList.remove("qp-enter");
      void main.offsetWidth; // restart the animation
      main.classList.add("qp-enter");
    });
  }

  running?.skipTransition(); // a quick second click goes straight to the newest page
  html.dataset.transition = kind;
  const vt = document.startViewTransition(update);
  running = vt;
  vt.ready.catch(() => {}); // rejects when skipped (a newer navigation), which is expected
  const done = () => {
    if (running === vt) { running = null; delete html.dataset.transition; }
  };
  vt.finished.then(done, done);
  return vt.finished.catch(() => {});
}
