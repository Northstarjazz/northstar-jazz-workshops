# Switchover checklist

Going from the staging branch to production. In order.

1. **Decide the cutover moment.** The live site is replaced wholesale; there
   is no partial state.

2. **Move the files.** Everything in `redesign/` moves to the repo root:
   the built `.html` pages, `css/`, `js/`, `img/`, `fonts/`, `favicon.ico`,
   `site.webmanifest`, `sitemap.xml`, `robots.txt`, `_redirects`, plus
   `_src/` and `build.py` so the site stays rebuildable.

3. **Delete `_headers`.** It carries a site-wide `noindex`. Correct for
   staging, catastrophic for production. Netlify adds no noindex of its own
   to branch deploys, which is why the file has to exist until this step.

   **Delete `review.html` at the same time.** It is the internal walk-through
   checklist, unlinked and noindexed, and has no business on the live site.

4. **Delete the old pages** being replaced, and the six dead ones:
   `play.html`, `play-v2.html`, `play-v3.html`, `play-v2.backup.html`,
   `foundations.html`, `go.html`.

5. **Merge the root `_redirects` into the new one.** The redesign's copy
   already carries the live rules plus the new ones, so check for drift
   rather than assuming.

6. **Remove the staging context** from `netlify.toml` once the branch is
   retired, or keep it pointed somewhere harmless.

7. **Verify on production:** the enrolment widgets render, analytics fires,
   `/get-involved` and the other redirects resolve, and `x-robots-tag` is
   absent. Re-submit `sitemap.xml` in Search Console.

## Still open at the time of writing

- Eventbrite ticket URL for the New Jazz Underground clinic, 9 Jan 2027.
  Its Reserve buttons currently open an email.
- `/vocal-jazz-ensembles` and `/jazz-voice-lab` currently redirect rather
  than exist. Vocal ensembles are an active programme in MyMusicStaff, so
  that one may deserve a real page.
- Real-device testing beyond a desktop browser.
