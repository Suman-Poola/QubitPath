// The legal pages: #/privacy, #/terms and #/accessibility, linked from the footer on every page.
//
// Written from the FTC's COPPA guidance (ftc.gov "Complying with COPPA: Frequently Asked Questions"), California's
// privacy-policy law (CalOPPA, Bus. & Prof. Code § 22575: effective date, Do Not Track, third-party tracking),
// W3C's "Developing an Accessibility Statement" (w3.org/WAI/planning/statements), Cloudflare's privacy policy and
// its Web Analytics documentation (developers.cloudflare.com/web-analytics: what it collects, no cookies, retention).
// They describe what the site actually does: if it starts collecting anything more (accounts, other analytics, a
// contact form, the AI tutor), these pages must change first. docs/decisions.md D34 and D35 have the background.

import { button, feedback, h, md, mount, pageHeader } from "../ui.js";
import * as store from "../state.js";

export const CONTACT = "privacy@ancillia.org";
const UPDATED = "December 8, 2026";
const mail = `[${CONTACT}](mailto:${CONTACT})`;

const PRIVACY = `
**Effective date:** ${UPDATED}

## The short version

- Ancillia doesn't collect personal information. There are no accounts, sign-ups, forms, cookies, ads or
  third-party trackers.
- We count visits with Cloudflare Web Analytics, which tells us which pages are used and how fast they load,
  without cookies and without identifying or following anyone.
- Your progress is saved **only in your own browser**, on your device. We never see it, and you can delete it
  below at any time.
- Our web host, Cloudflare, handles basic technical information (like your IP address) to deliver the site and
  protect it from attacks, as every web host does.

## Who we are

Ancillia (ancillia.org) is a free website for learning quantum computing, created by Suman Poola in Illinois,
United States. Questions about this policy: ${mail}.

## What's saved on your device

To remember where you are, Ancillia saves these in your browser's storage ("local storage"):

- the pathway you chose (Elementary, Proficient or Erudite) and your goal
- the display name you type on Home, if you type one (a nickname is fine)
- which lessons and steps you've finished, your XP, and your quiz scores
- code you change in the Erudite code editor

While a tab is open it also keeps a note of which list you opened a lesson from, which is deleted when you close
the tab. None of this is sent to us or anyone else: it stays in this browser on this device, and other people
using the same browser can see it. It isn't a cookie and isn't used to track you.

**To delete it**, use the button at the bottom of this page, or clear this site's data in your browser's
settings.

## What our web host handles

Ancillia is hosted on Cloudflare Pages. When your browser asks for a page, Cloudflare necessarily receives
technical information such as your IP address, browser type and the address of the page requested. It uses this
to deliver the site and block attacks, as a service provider working for us under the
[Cloudflare Privacy Policy](https://www.cloudflare.com/privacypolicy/). Cloudflare may show us summary traffic
statistics and the details of requests its security systems block. We use these only to keep the site working
and safe, never to identify or follow anyone.

## Analytics

To learn which lessons are used and whether pages load quickly, Ancillia uses
[Cloudflare Web Analytics](https://www.cloudflare.com/web-analytics/). A small script from Cloudflare measures each
page visit and sends Cloudflare:

- the page visited (without anything after a "?" in its address)
- the website you came from, if any
- your country, and your browser, operating system and type of device (computer, tablet or phone)
- how long the page took to load and respond

It **doesn't use cookies or your browser's storage**, doesn't "fingerprint" your device, doesn't follow you to
other websites and doesn't build a profile of you. Cloudflare's servers see your IP address when the script reports
a visit, as they do for every page, but the analytics doesn't use it to identify you. Cloudflare keeps the detailed
records for 7 days and then only summaries, and we see only totals, such as "120 visits to this lesson from
Canada this week". We use these numbers only to understand and improve Ancillia, never for advertising.

Apart from that script, everything the site uses (fonts, maths display, the code editor, and the Python that runs
your code) comes from ancillia.org itself.

## Children's privacy

Ancillia is designed for students, including children under 13. The Children's Online Privacy Protection Act
(COPPA) protects personal information collected from children. Ancillia doesn't ask children for personal
information, has no chat, comments or ways to post or share anything, and keeps progress on the child's own
device. The analytics described above counts visits without cookies or anything that recognises a child from
one visit to the next, and is used only to run and improve the site. Ancillia keeps no student records, so it holds
no student information covered by Illinois's Student Online Personal Protection Act (SOPPA). If any of this ever
changes, for example if we add accounts, we will update this policy first and get verifiable consent from a parent
before collecting any personal information from a child.

If a child emails us, we will only use their email to reply (to the child once, or to a parent) and then delete
it. Parents and guardians can contact us at ${mail} with any question.

## If you email us

If you write to ${CONTACT}, we receive your email address and message. We use them only to answer you, don't
add you to any list, and delete them when they're no longer needed. Children should ask a parent before emailing.

## Links to other websites

Lessons link to other sites, such as IBM Quantum Learning, the Qiskit documentation and our project on GitHub.
They have their own privacy policies, which apply once you're there.

## Do Not Track and other privacy signals

Ancillia doesn't track you across websites over time and doesn't allow third parties to do so. The analytics
counts visits the same way whether or not your browser sends a "Do Not Track" or Global Privacy Control signal,
because it never identifies or follows anyone: you get that level of privacy either way. If you'd rather not be
counted at all, a content blocker that blocks static.cloudflareinsights.com stops the script, and the site works
the same without it.

## Security

The site is served only over HTTPS, runs no code from other companies except Cloudflare's analytics script, and
uses a strict Content Security Policy.
Your code in the Erudite editor runs inside your own browser, not on a server. To report a security problem,
email ${mail} (see also [/.well-known/security.txt](/.well-known/security.txt)).

## Your choices and rights

Because we don't hold personal information about you, there is normally nothing for us to look up, correct or
delete. You control what's saved on your device and can delete it at any time. Wherever you live, if you have a
question or request about your information, email ${mail} and we'll answer it.

## Changes to this policy

If this policy changes, we'll post the new version on this page and update the effective date at the top. If a
change means collecting personal information, we'll make that clear on the home page before it happens.
`;

const TERMS = `
**Effective date:** ${UPDATED}

These terms are the rules for using Ancillia (ancillia.org). By using the site you agree to them. If you're under
18, please read them with a parent or guardian. Students under 13 should use Ancillia with a parent, guardian or
teacher's permission.

## What Ancillia is

A free educational website about quantum computing, with lessons, a simulator, quizzes and, in the Erudite
pathway, a code editor that runs Python in your browser. There are no accounts and nothing to pay for.

## Using the site

You may use Ancillia for learning and teaching. Please don't:

- try to break, overload or get around the site's security, or interfere with other people's use of it
- copy large parts of the site to republish them as your own, or use it to build a competing product
- pretend to be Ancillia or suggest that we endorse you

## The code editor

Code you write or change in the Erudite editor runs inside your own browser, in a sandbox, and is saved only on
your device. You're responsible for the code you run. The editor runs Ancillia's own Python version of part of
Qiskit, which is tested to give the same results as Qiskit for the lessons but doesn't include all of Qiskit.

## Our content

Ancillia's lessons, quizzes, activities, design and code are © 2026 Suman Poola. Teachers, students and families
are welcome to use them for personal study and in classrooms, and to link to any page. For other uses, such as
republishing or commercial use, please ask first at ${mail}.

Lessons quote and link to their sources, mainly IBM Quantum Learning and the Qiskit documentation, which belong to
their owners. IBM, IBM Quantum and Qiskit are trademarks of International Business Machines Corporation. Ancillia
is an independent project and isn't affiliated with or endorsed by IBM.

## Open-source software

Ancillia is built with open-source software, used under its licences:

| Software | Licence |
|---|---|
| [KaTeX](https://katex.org) (maths display) | [MIT](/vendor/katex/LICENSE) |
| [marked](https://marked.js.org) (text formatting) | [MIT](/vendor/marked/LICENSE.md) |
| [CodeMirror](https://codemirror.net) (code editor) | [MIT](/vendor/codemirror-6.44.2/LICENSE) |
| [Pyodide](https://pyodide.org) (Python in the browser) | [MPL-2.0](/vendor/pyodide-0.27.7/LICENSE) |
| [NumPy](https://numpy.org) (numerical Python) | [BSD-3-Clause](https://numpy.org/doc/stable/license.html) |
| IBM Plex Sans, IBM Plex Mono and Rajdhani (fonts) | SIL Open Font License 1.1 ([Plex Sans](/fonts/OFL-ibm-plex-sans.txt), [Plex Mono](/fonts/OFL-ibm-plex-mono.txt), [Rajdhani](/fonts/OFL-rajdhani.txt)) |

## No guarantees

We work hard to make the lessons accurate and the site reliable, and every simulator result is tested against
Qiskit. But Ancillia is provided "as is" and "as available", without warranties of any kind, to the extent the law
allows. It's for learning, not professional, academic-credit or engineering advice, and we may change, pause or
stop any part of it.

## Limitation of liability

To the extent the law allows, Ancillia and its creator aren't liable for any indirect or consequential loss, or
any loss of data, arising from using the site. Nothing in these terms limits rights you have under the law that
can't be limited.

## Privacy

The [Privacy Policy](#/privacy) explains what happens to information when you use Ancillia (in short: we don't
collect personal information).

## Changes

We may update these terms. The new version will be posted here with a new effective date, and using the site
after that means you accept it.

## Governing law

These terms are governed by the laws of the State of Illinois, USA, without regard to its conflict-of-law rules.
If you live somewhere whose laws give you more protection, you keep that protection.

## Contact

Questions about these terms: ${mail}.
`;

const ACCESSIBILITY = `
**Last reviewed:** ${UPDATED}

Ancillia is for every learner, including people with disabilities, so we aim for the site to be usable with a
keyboard, a screen reader, zoom, and reduced motion.

## Standard

We aim to meet the [Web Content Accessibility Guidelines (WCAG) 2.2](https://www.w3.org/TR/WCAG22/) at level AA.

## What we do

- Every page and lesson can be used with a keyboard alone, with visible focus and a "Skip to content" link.
- Buttons, charts, circuit diagrams and quiz answers have text labels for screen readers, and results are announced
  as they change.
- Maths is shown with KaTeX, which includes a version screen readers can read.
- Colours meet WCAG contrast ratios, and nothing relies on colour alone.
- Pages stay usable at 400% zoom and on phone-sized screens, without sideways scrolling.
- Animations and smooth scrolling switch off when your device asks for reduced motion.
- Before each release, an automated checker (axe-core) scans every page and every lesson step, and we test
  with the keyboard. See "How we checked" below.

## Known limitations

- **Code editor (Erudite):** inside the editor, Tab indents code. To move on with the keyboard, press Esc and
  then Tab. The first time you press Run, about 17 MB of Python downloads, which can take a while on a slow
  connection.
- **Interactive diagrams** such as the Bloch sphere are visual. The same information is given in text next to
  them.
- **Links to other sites** (IBM Quantum Learning, the Qiskit documentation) aren't ours, and we can't vouch for
  their accessibility.

## Compatibility

Ancillia works in current versions of Chrome, Edge, Firefox and Safari, on computers, tablets and phones, with
JavaScript turned on. The code editor needs a browser that supports WebAssembly (all of these do).

## How we checked

Self-evaluation: automated axe-core scans of every page and lesson screen in Chrome, plus manual keyboard testing,
at computer and phone screen sizes. We haven't yet had an independent audit or testing with every screen reader.

## Feedback

If anything on Ancillia is hard to use, please tell us at ${mail}. Say which page, and what you were trying
to do. We aim to reply within a week, and if we can't fix something quickly we'll help you get the information
another way.
`;

const PAGES = {
  privacy: { title: "Privacy Policy", subtitle: "What Ancillia does (and doesn't do) with information about you.", text: PRIVACY, data: true },
  terms: { title: "Terms of Use", subtitle: "The rules for using Ancillia, in plain language.", text: TERMS },
  accessibility: { title: "Accessibility", subtitle: "How Ancillia works for every learner, and how to tell us when it doesn't.", text: ACCESSIBILITY },
};

// The privacy page's controls for what this browser has saved.
function deviceData() {
  const status = h("p", { class: "qp-muted", "aria-live": "polite" });
  const resetProgress = () => {
    store.reset();
    status.textContent = "Your progress on this device has been reset. Your pathway is still selected.";
  };
  const deleteAll = () => {
    store.clearAll();
    status.textContent = "Everything Ancillia saved in this browser has been deleted.";
  };
  return h("section", { class: "qp-legal-data", "aria-labelledby": "qp-legal-data" },
    h("h2", { id: "qp-legal-data" }, "Your data on this device"),
    store.storageAvailable() === false
      ? feedback("warning", "This browser is blocking site storage, so nothing is being saved: progress lasts until the page is closed.")
      : h("p", {}, "Reset progress starts every pathway again. Delete everything also removes your pathway, name, goal and code edits."),
    h("div", { class: "qp-row" },
      button("Reset progress", resetProgress),
      button("Delete everything Ancillia saved", deleteAll)),
    status);
}

export function page(name) {
  const p = PAGES[name];
  return {
    render(root) {
      mount(root, h("div", { class: "qp-narrow qp-legal" },
        pageHeader(p.title, p.subtitle),
        md(p.text, { cls: "qp-md qp-legal-text" }),
        p.data ? deviceData() : null));
    },
  };
}
