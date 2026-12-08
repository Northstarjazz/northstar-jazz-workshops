# North Star Jazz Workshops — redesign (staging)

Nothing in this folder is live. It sits alongside the current site so the two can
be compared, and so a switchover is a move, not a rewrite.

## How a page gets built

Pages are assembled from parts, then committed as plain HTML. Netlify runs no
build step — it serves the committed `.html` files directly.

```
_src/partials/   topbar, nav, footer, head, foot   ← edit the chrome HERE, once
_src/pages/      the body of each page, nothing else
_src/pages.json  title, meta description and canonical path per page
build.py         assembles them into *.html at this folder's root
```

Change the nav, run `python3 build.py`, and every page has the new nav. That is
the whole point: there are fifteen-odd pages coming, and hand-editing the nav in
all of them is how a site ends up with one page quietly out of date.

```bash
python3 build.py            # build and write
python3 build.py --check    # report problems, write nothing  (use before a push)
```

`build.py` fails loudly on the things that have actually bitten us: unbalanced
CSS braces, a `--` inside an HTML comment (it closes the comment early and dumps
the rest as page text), span mismatches, missing assets, more or fewer than one
`<h1>`, an `<a>` with no `href`, and any base64 image that crept back in.

### Adding a page

1. Write the body — everything between the nav and the footer — to
   `_src/pages/your-page.html`. No `<html>`, `<head>`, `<nav>` or `<footer>`.
2. Add an entry to `_src/pages.json` with its title, description and path.
3. `python3 build.py`

A page needing its own `<head>` additions (structured data, say) can start with:

```
<!--HEAD
<script type="application/ld+json">…</script>
HEAD-->
```

## Assets

| | |
|---|---|
| `css/nsjw.css` | the whole site. 23 KB. Three media queries: 900px, 560px, reduced-motion |
| `js/nsjw.js` | mobile nav + scroll reveals. Degrades to a plain visible page without JS |
| `img/` | real image files, shared across pages and cached |

Pages reference assets root-absolute (`/css/…`, `/img/…`) so a page in a
subfolder like `/events/` resolves the same as one at the root.

**Colour is law, not taste.** Measured contrast on the taupe background: navy
7.41:1 is the only safe body-text colour. Red (3.33) and olive (3.24) pass at
display size only. Mustard, rose and white are fills, never text on taupe.
Navy on mustard is 5.51; taupe on navy is 11.63.

Because of that, three text-safe variants exist and must be used for anything
under roughly 19px: `--olive-t` `#4b5240`, `--red-t` `#93292e`, and
`--mustard-t` `#866814`. The full-strength `--olive` and `--red` are for
headlines, rules, borders and fills. `build.py` fails the build if either is
used on small text — the eyebrow labels shipped at 3.24:1 for weeks before that
check existed.

**Photo duotones come in three strengths**, set once as `--tint-navy` `.26`,
`--tint-red` `.15` and `--tint-olive` `.18`. They are not interchangeable: red
reads far hotter than navy at the same opacity, and a red wash at `.3` turns a
portrait pink. Every photo tint on the site references one of these three
variables rather than a literal number.

**Type follows the 2027 brand system.** Poppins (SIL OFL) for body and
headlines, BN Cringe Sans Bold for headline accents. The emphasis rule is from
page 7 of the brand guide: the accent word changes *typeface*, not just colour,
so `<span class="red">` switches to `--accent` and takes an accent colour.

BN Cringe Sans is commercial. North Star holds a desktop licence plus a webfont
licence for northstarjazzworkshops.com only. It is served from our own origin
from `/fonts`, never inlined or hot-linked, per EULA section 9. Only Bold and
Medium ship. **Do not copy the font files to another site or project.**

## Known gaps before this can go live

- ~~Links are still `href="#"`.~~ Fixed. Every internal link resolves, and
  `build.py` now fails the build on a dead one.
- ~~The logo is raster.~~ Fixed. The real vector lockups are in `img/`
  (`logo-horizontal.svg`, `logo-primary.svg`, each with a `-rev` version for
  dark backgrounds). Icons and `og-default.png` are rendered from the vector.
- **Every template now exists.** Sixteen pages are built. What is left is
  filling templates in, not designing: the individual course pages
  (foundations-of-jazz, improv-lab, jazz-voice-lab, jazz-singers-playground,
  open-spaces-ensemble, jam-session-skills-for-singers) and
  vocal-jazz-ensembles.
- **Starter Sessions are gone** from private lessons, as of December 2026. The
  page leads with monthly rates instead. The four price tiers in that block are
  placeholders built from the published $159&ndash;$379 range and still need
  real numbers.
- **Per-teacher booking URLs.** Every "Book a lesson" button routes to the
  enquiry form. Teachers with MyMusicStaff instant booking each need their own.
- **No Eventbrite listing** for the New Jazz Underground clinic yet, so its
  Reserve buttons open an email.
- **The instructors and private-lessons pages are photo-heavy** — around 1 MB of
  portraits each, though they share the same files so the second page is
  cached, and everything below the fold is lazy-loaded.
- **Template slots are unfilled.** The course and clinic templates have
  placeholder CTAs. A real course page also needs its MyMusicStaff sign-up
  widget block ID — see the pattern on the live `jazz-guitar-foundations.html`.
- **Structural cleanup carried over from the audit:** six dead files to delete,
  the sitemap to reconcile, and the literal `/events/[slug]` placeholder to fix.
- **Untested against the new CSS:** the MyMusicStaff forms, the Calendly embeds,
  and Eventbrite.

## Publishing

Through GitHub Desktop, never `git push` from a shell. Run
`python3 build.py --check` first.
