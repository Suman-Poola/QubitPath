# Ancillia
Learning Platform for students of all ages to deepen/introduce their understanding of Quantum Computing

## Run it

Double-click `run.bat`, or in PowerShell:

```powershell
.\run.ps1            # http://localhost:8501, reachable from this computer only
.\run.ps1 -Lan       # also reachable from other devices on your network (e.g. to test on a phone)
.\run.ps1 -Dev       # show full error details in the browser while you work on the code
```

The first run installs the packages in `requirements.txt`. Tests: `python -m unittest discover tests`.

## Hosting (Render)

Ancillia runs on Render as a Python web service, deployed from this GitHub repo's `main` branch (D30). `render.yaml`
holds the same settings as a Blueprint (New > Blueprint in Render). Settings:

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true` |
| Health check path | `/_stcore/health` |
| Memory | 1 GB or more (the app peaks around 300 MB with one visitor) |

Python's version comes from `.python-version`. The live site has no secrets file, so sign-in stays off and everyone
learns as a guest; add one only when accounts are ready (D29).

### Pointing ancillia.org at Render (Cloudflare)

1. In Render, open the service's **Settings > Custom Domains** and add `ancillia.org` and `www.ancillia.org`
   (a Blueprint adds both itself).
2. In Cloudflare **DNS**, add two `CNAME` records with the target `<service>.onrender.com` (shown in Render): name `@`
   for `ancillia.org` (Cloudflare flattens it) and name `www`. Start them as **DNS only** (gray cloud) so Render can
   verify the domain and issue its certificates.
3. Once Render shows both domains as verified, you may switch them to **Proxied** (orange cloud). If you do, set
   **SSL/TLS** to **Full (strict)**; "Flexible" makes an endless redirect loop. Streamlit needs WebSockets, which
   Cloudflare allows by default (**Network > WebSockets**).
4. Check `https://ancillia.org/_stcore/health` returns `ok`, then open the site and run through one lesson.

## The JavaScript site (Cloudflare Pages)

`web/` is a second version of Ancillia that runs entirely in the browser, so it can be hosted for free on Cloudflare
Pages with no server (D32). It has the landing page, lessons, activities, lab, quizzes, the progress dashboard
(Analytics / My Progress / My Stats) and the grown-ups page; it leaves out the AI parts (Professor Qubit, the
forecast and support-risk models) and sign-in for now. Progress is saved in the
learner's browser.

- **Content comes from the Python app.** After changing lessons, quizzes or landing copy in Python, run
  `python tools/export_web.py` to regenerate `web/data/content.js` (tests/test_web.py fails until you do).
- **Try it locally:** `python tools/serve_web.py`, then open http://localhost:8000. It sends the site's real
  headers and tells the browser to check for newer files, so edits show on a normal refresh.
- **Check pages:** `python tools/web_check.py landing lessons lesson/EL1 --level Elementary` reports JavaScript
  errors and failed requests; `dev/widgets` shows every interactive widget with its real content.
- **Erudite code editor:** Erudite walkthroughs pair the text with an editor (CodeMirror) running Python in the
  browser (Pyodide) with `web/py/qiskit`, a Qiskit-compatible subset (D33). Starter code lives in
  `web/py/lessons/<lesson id>.py`, one `# %% Step N` cell per step that needs its own; `tests/test_ide.py` runs every
  cell under real Qiskit and the subset and compares the results. `python tools/vendor_ide.py` re-downloads the
  editor and Python into versioned folders in `web/vendor/`.
- **Legal pages and contact:** Privacy, Terms and Accessibility live in `web/js/pages/legal.js` (D34). Their
  contact, privacy@ancillia.org, needs Cloudflare Email Routing: in the Cloudflare dashboard open ancillia.org >
  **Email > Email Routing**, enable it (it adds the MX and SPF records), add and verify your own inbox as a
  destination, then create the custom address `privacy` that sends to it. Routing only receives mail: replies come
  from your own address. Renew the `Expires` date in `web/.well-known/security.txt` every year (a test fails a
  month before it lapses). After the first deploy, check that https://ancillia.org/.well-known/security.txt loads.
- **Analytics:** Cloudflare Web Analytics (D35). In the Cloudflare dashboard open **Workers & Pages >** the project
  **> Metrics** and select **Enable** under Web Analytics. Cloudflare adds its script on the next deploy. Then open
  the site with the browser console showing and check for Content Security Policy errors. Use only this analytics:
  anything else needs the privacy policy and `web/_headers` updated first (a test checks).
- **Deploy:** in Cloudflare, **Workers & Pages > Create > Pages > Connect to Git**, pick this repo, set the
  **production branch** to `js-rebuild` (the branch ancillia.org serves; `main` keeps deploying the Streamlit app
  to Render), leave the build command empty and set the **build output directory** to `web`. Then add
  `ancillia.org` under **Custom domains**. To change the branch later: **Settings > Builds & deployments > Branch
  control**. `web/_headers` sets the security headers (only ancillia.org itself may supply scripts, styles and
  fonts, apart from Cloudflare's analytics script).
