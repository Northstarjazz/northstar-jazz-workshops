#!/usr/bin/env python3
"""
North Star Jazz Workshops - static page builder.

Assembles the pages in _src/pages/ with the shared chrome in _src/partials/
and writes finished HTML to the redesign folder root.

    python3 build.py           build every page
    python3 build.py --check   build to memory and report problems, write nothing

Why this exists: the topbar, nav and footer are identical on every page. Edit
them once in _src/partials/ and rebuild, rather than editing fifteen files and
missing one. The generated .html files ARE committed - Netlify serves them
directly and runs no build step.
"""

import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "_src")
PARTIALS = os.path.join(SRC, "partials")
PAGES = os.path.join(SRC, "pages")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def out_path(url_path):
    """Where a page's canonical URL means the file has to live on disk.

    Netlify serves /events from events/index.html, so the source filename and
    the output filename are not the same thing. The URL in pages.json is the
    single source of truth; this derives the file from it.
    """
    p = url_path.strip("/")
    if not p:
        return "index.html"
    if p == "404":
        return "404.html"
    if "/" in p:                       # /community-programs/jam-sessions
        return p + ".html"
    if p in DIRECTORY_PAGES:           # /events -> events/index.html
        return p + "/index.html"
    return p + ".html"


# Pages that are a section index and should resolve as a bare directory URL.
DIRECTORY_PAGES = {"events"}


def build_one(name, meta, chrome):
    body = read(PAGES, name)

    # a page may carry its own <head> additions in an HTML comment at the top:
    #   <!--HEAD
    #   <script type="application/ld+json">...</script>
    #   HEAD-->
    head_extra = ""
    m = re.match(r"\s*<!--HEAD\n(.*?)\nHEAD-->\n?", body, re.S)
    if m:
        head_extra = m.group(1).rstrip() + "\n"
        body = body[m.end():]

    head = chrome["head"]
    for key, val in (
        ("{{TITLE}}", meta["title"]),
        ("{{DESCRIPTION}}", meta["description"]),
        ("{{PATH}}", meta["path"]),
        ("{{HEAD_EXTRA}}", head_extra),
    ):
        head = head.replace(key, val)

    # A paid-ads landing page runs without the site nav on purpose: every link
    # out of it is a visitor who cost money to get there and left. "bare" swaps
    # the topbar and nav for a brand bar, and the footer for a minimal one.
    if meta.get("chrome") == "bare":
        return (
            head
            + '\n<header class="barebar"><a class="brand" href="/">'
            '<img class="lockup" src="/img/logo-horizontal.svg" '
            'alt="North Star Jazz Workshops" width="232" height="71"></a></header>\n\n'
            + body.strip("\n")
            + '\n\n<footer class="barefoot"><div class="wrap">'
            '<p>&copy; 2026 North Star Jazz Workshops &middot; '
            '407 Central Ave SE, Minneapolis, MN 55414</p>'
            '<p><a href="mailto:hello@northstarjazzworkshops.com">'
            'hello@northstarjazzworkshops.com</a> &middot; '
            '<a href="tel:651-587-2197">651-587-2197</a></p>'
            "</div></footer>\n"
            + chrome["foot"]
        )

    return (
        head
        + "\n" + chrome["topbar"]
        + "\n\n" + chrome["nav"]
        + "\n\n" + body.strip("\n")
        + "\n\n" + chrome["footer"]
        + chrome["foot"]
    )


def check(name, html):
    """Cheap structural checks that have each caught a real bug before."""
    problems = []

    if html.count("{{") or html.count("}}"):
        leftover = set(re.findall(r"\{\{[A-Z_]+\}\}", html))
        # template slots are intentional on *-template pages
        if "template" not in name:
            problems.append("unfilled placeholders: %s" % ", ".join(sorted(leftover)))

    if html.count("<!--") != html.count("-->"):
        problems.append("unbalanced HTML comments (%d open, %d close)"
                        % (html.count("<!--"), html.count("-->")))
    if "--" in re.sub(r"<!--|-->", "", "".join(re.findall(r"<!--.*?-->", html, re.S))):
        problems.append("a double hyphen inside a comment will close it early")

    opens = len(re.findall(r"<span[\s>]", html))
    closes = html.count("</span>")
    if opens != closes:
        problems.append("span mismatch (%d open, %d close)" % (opens, closes))

    h1 = len(re.findall(r"<h1[\s>]", html))
    if h1 != 1:
        problems.append("expected exactly one <h1>, found %d" % h1)

    if re.search(r"<a(?=[\s>])(?![^>]*href=)", html):
        problems.append("an <a> tag with no href")

    if "data:image" in html:
        problems.append("a base64 image is inlined - it belongs in /img/")

    # Venue naming. "Jazz Central Studios" is still correct as a partner credit
    # and in the 2024 history, but not as the venue for a class. Checked across
    # line breaks, because a single-line grep missed exactly that once.
    flat = re.sub(r"\s+", " ", html)
    # A spelled-out roster count goes stale the moment someone joins or
    # leaves, and nobody thinks to grep for "Thirteen".
    for word in ("Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen"):
        if re.search(word + r"\s+working", flat):
            problems.append("hard-coded roster count in a headline: %r" % word)

    for phrase in ("meets twice a month at Jazz Central",
                   "Hosted at Jazz Central",
                   "hosted at Jazz Central Studios, Minneapolis"):
        if phrase in flat:
            problems.append("stale venue wording: %r" % phrase)

    for ref in set(re.findall(r'(?:src|href)="(/(?:img|css|js)/[^"]+)"', html)):
        if not os.path.exists(os.path.join(ROOT, ref.lstrip("/"))):
            problems.append("missing asset %s" % ref)

    if not re.search(r'<title>.+</title>', html):
        problems.append("empty or missing <title>")
    if not re.search(r'<meta name="description" content=".+"', html):
        problems.append("empty or missing meta description")

    # Three descriptions had been cut to exactly 175 characters, which left
    # one of them ending "...and find your foot". Google shows these verbatim,
    # so a description that stops mid-sentence is a defect, not a detail.
    m = re.search(r'<meta name="description" content="([^"]+)"', html)
    if m:
        desc = m.group(1).strip()
        if len(desc) > 165:
            problems.append("meta description is %d chars, over the 165 "
                            "that search results show" % len(desc))
        if desc and desc[-1] not in ".!?":
            problems.append("meta description does not end in a full stop, "
                            "which usually means it was cut off: %r"
                            % desc[-40:])

    # Both analytics tags, on every page. Clarity went missing from the whole
    # redesign for months because nothing checked: it fails silently, the page
    # looks perfect, and the only symptom is recordings that never arrive.
    if html.count("googletagmanager.com/gtag/js?id=G-896FKT56BM") != 1:
        problems.append("Google Analytics loader is missing or duplicated")
    if "gtag('config', 'G-896FKT56BM')" not in html:
        problems.append("Google Analytics config call is missing")
    if "wtvei5x13g" not in html:
        problems.append("Microsoft Clarity tag is missing")

    # Notes-to-self leaking into visible copy. The Berlin cross-promo on the
    # clinic page shipped the words "TO CONFIRM: exact date and set time" to
    # anyone reading it. Comments are fine; body text is not.
    # Headline emphasis has to be class="red" or class="m". Those switch the
    # face to the accent font as well as the colour. An inline colour looks
    # almost right, which is why the clinic page sat in the wrong typeface
    # without anyone noticing.
    if re.search(r'<h[1-3][^>]*>[^<]*<span style="color', html):
        problems.append('headline emphasis uses an inline colour instead of '
                        'class="red" or class="m", so it keeps the body font')

    # An unclosed <div> does not error, it just quietly swallows everything
    # after it into the wrong container. The events page shipped with one and
    # the decorative shapes ended up sitting on top of the buttons.
    opens = len(re.findall(r'<div\b', html))
    closes = len(re.findall(r'</div>', html))
    if opens != closes:
        problems.append("<div> tags do not balance: %d open, %d closed (%+d)"
                        % (opens, closes, opens - closes))

    # The Calendly account is on the Free plan, which permits exactly one
    # ACTIVE event type. Three exist; two are switched off and their links
    # return "this event type is not active" to the public while still looking
    # like valid URLs to anyone signed in. /15min was a hard 404 and /30min was
    # one of the deactivated ones, so for a while every booking link on the
    # site was dead. The one live type is now /chat-with-ben. If the plan or
    # the active type ever changes, this list is the thing to update -- and
    # check the link in a signed-out browser, because signed in it lies.
    LIVE_CALENDLY = {"chat-with-ben"}
    for m in re.findall(r'calendly\.com/hello-northstarjazzworkshops/([^"?]+)', html):
        if m.strip('/') not in LIVE_CALENDLY:
            problems.append("Calendly path /%s is not the active event type "
                            "(only /%s is live on the Free plan)"
                            % (m.strip('/'), "/".join(sorted(LIVE_CALENDLY))))

    visible = re.sub(r'<!--.*?-->', '', html, flags=re.S)
    for marker in ("TO CONFIRM", "TODO", "FIXME"):
        if marker in visible:
            problems.append("%r appears in visible page copy, not just a "
                            "comment" % marker)

    return problems


def main():
    dry = "--check" in sys.argv
    chrome = {k: read(PARTIALS, k + ".html").strip("\n")
              for k in ("topbar", "nav", "footer", "foot")}
    chrome["head"] = read(PARTIALS, "head.html")

    pages = json.loads(read(SRC, "pages.json"))

    failed = 0
    built = {}
    link_targets = set()

    # *-template.html in _src/pages are reference files to copy when making a
    # new page. They are deliberately absent from pages.json so they never
    # publish, but they are still checked so they cannot rot.
    for f in sorted(os.listdir(PAGES)):
        if f.endswith("-template.html") and f not in pages:
            problems = check(f, build_one(f, {"title": f, "description": "Reference template.",
                                              "path": "/" + f[:-5]}, chrome))
            print("ref  %-40s %s" % (f, "ok" if not problems else "FAIL"))
            for pr in problems:
                failed += 1
                print("       - %s" % pr)

    for name in sorted(pages):
        html = build_one(name, pages[name], chrome)
        problems = check(name, html)
        dest = out_path(pages[name]["path"])
        built[dest] = html
        if not dry:
            full = os.path.join(ROOT, dest)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(html)
        flag = "FAIL" if problems else "ok  "
        print("%s %-40s %6.1f KB" % (flag, dest, len(html) / 1024))
        for p in problems:
            failed += 1
            print("       - %s" % p)

    # Anchors have to land somewhere. Twenty-eight links across the site
    # pointed at /#get-started while the homepage carried no such id, so every
    # "Get Started" button dropped the reader at the top of the homepage and
    # the sign-up form was never reached. Nothing visibly broke, which is why
    # it survived so long.
    home_ids = set(re.findall(r'id="([^"]+)"', built.get("index.html", "")))
    for dest, html in sorted(built.items()):
        own_ids = set(re.findall(r'id="([^"]+)"', html))
        for href in re.findall(r'href="(/?#[^"]+)"', html):
            frag = href.lstrip("/").lstrip("#")
            target, where = (home_ids, "the homepage") if href.startswith("/#") \
                else (own_ids, dest)
            if frag and frag not in target:
                failed += 1
                print("FAIL %s links to #%s, which does not exist on %s"
                      % (dest, frag, where))

    # a stylesheet that does not balance takes the whole site down silently
    css = read(ROOT, "css", "nsjw.css")
    if css.count("{") != css.count("}"):
        failed += 1
        print("FAIL css/nsjw.css braces do not balance (%+d)"
              % (css.count("{") - css.count("}")))

    # Olive and red are display-only on the taupe backgrounds - they measure
    # 3.2:1 and 3.3:1, which fails AA for anything under large-text size.
    # Small text must use --olive-t / --red-t. This check caught it once.
    for rule in re.findall(r"\{[^{}]*\}", css):
        if "--olive)" not in rule and "--red)" not in rule:
            continue
        if "color:var(--olive)" not in rule and "color:var(--red)" not in rule:
            continue
        size = re.search(r"font-size:([\d.]+)(px|rem)", rule)
        if not size:
            continue
        px = float(size.group(1)) * (16 if size.group(2) == "rem" else 1)
        bold = re.search(r"font-weight:([789]00|bold)", rule)
        if px < (18.66 if bold else 24):
            failed += 1
            print("FAIL olive/red used as small text (%.0fpx) - use --olive-t "
                  "or --red-t:\n       %s" % (px, rule.strip()[:110]))

    # Colour has to come from the palette. Every hex in the stylesheet or in
    # page markup must be a brand value, one of the declared derived tokens,
    # or plain black/white. The blue-greys of the old navy system survived the
    # rebrand in 26 declarations because nothing was checking, and a cool grey
    # on a warm taupe page is the kind of wrong that reads as "cheap" without
    # anyone being able to say why. The labelled swatches in the brand PDF are
    # the authority (the artwork in that PDF is drawn a shade off its own
    # labels; the labels win).
    PALETTE = {
        "#3f3f3f", "#c6373e", "#dbd2c6", "#deab22", "#677259", "#d08188",
        "#2f2f2f", "#d2c7b8", "#e6dfd4", "#4e5643", "#992a30", "#674f0f",
        "#45423d", "#514d47", "#595349", "#ad2f35",
        "#000", "#000000", "#fff", "#ffffff",
    }
    colour_files = [("css/nsjw.css", read(os.path.join(ROOT, "css/nsjw.css")))]
    colour_files += [(d, h) for d, h in sorted(built.items())]
    for name, text in colour_files:
        body = re.sub(r'/\*.*?\*/', '', text, flags=re.S)       # css comments
        body = re.sub(r'<!--.*?-->', '', body, flags=re.S)      # html comments
        body = re.sub(r'&#\d+;', '', body)                      # html entities
        for h in sorted(set(re.findall(r'#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?\b', body))):
            if h.lower() not in PALETTE:
                failed += 1
                print("FAIL %s uses %s, which is not in the brand palette"
                      % (name, h))

    # Every internal link must land somewhere. A dead nav link is the kind of
    # thing nobody notices until a visitor does.
    # Read the _redirects that actually ships, which is the one beside the
    # built pages. This used to look in the parent directory, so while the
    # site was building from redesign/ it was checking the old root file and
    # not the one being deployed. The fallback keeps that older layout working.
    redirects = set()
    rpath = os.path.join(ROOT, "_redirects")
    if not os.path.exists(rpath):
        rpath = os.path.join(os.path.dirname(ROOT), "_redirects")
    if os.path.exists(rpath):
        for line in read(rpath).splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                redirects.add(line.split()[0].rstrip("/") or "/")

    urls = {p["path"].rstrip("/") or "/" for p in pages.values()}
    dead = {}
    for name, meta in sorted(pages.items()):
        html = build_one(name, meta, chrome)
        for href in set(re.findall(r'href="(/[^"#]*)"', html)):
            target = href.rstrip("/") or "/"
            if target in urls or target in redirects:
                continue
            if target.startswith(("/img/", "/css/", "/js/", "/fonts/")):
                continue
            if os.path.exists(os.path.join(ROOT, target.lstrip("/"))):
                continue  # a real file at the root, e.g. /favicon.ico
            dead.setdefault(target, []).append(meta["path"])
    for target, where in sorted(dead.items()):
        failed += 1
        print("FAIL dead internal link %s  (on %s)" % (target, ", ".join(sorted(set(where)))))

    # Structured data is invisible: a JSON-LD block with a trailing comma is
    # silently discarded by Google and nothing on the page looks wrong. Parse
    # every block every build, and insist each page carries the Organization
    # record that ties the site to one entity.
    for dest, html in sorted(built.items()):
        blocks = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        if not blocks:
            failed += 1
            print("FAIL %s has no JSON-LD at all" % dest)
            continue
        types = []
        for i, raw in enumerate(blocks):
            try:
                types.append(json.loads(raw).get("@type", "?"))
            except ValueError as e:
                failed += 1
                print("FAIL %s JSON-LD block %d does not parse: %s"
                      % (dest, i + 1, e))
        if "EducationalOrganization" not in types:
            failed += 1
            print("FAIL %s is missing the sitewide Organization record" % dest)

    # Every .html file that ships has to be one the build produced. Two old
    # event pages (michael-ragonese-trio, otherlands-trio) sat at /events/ for
    # months after their dates passed: they had been dropped from pages.json so
    # the build stopped touching them, but the files were still deployed, and a
    # static file beats a 301 in _redirects, so the redirect pointing at /events
    # never fired. Stale pages serving themselves is the failure mode here.
    if not dry:
        owned = set(built)
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames
                           if d not in (".git", "_src", "img", "css", "fonts")]
            for fn in filenames:
                if not fn.endswith(".html"):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
                if rel not in owned:
                    failed += 1
                    print("FAIL %s ships but no source builds it -- delete it "
                          "or add it to pages.json (a stray file overrides any "
                          "_redirects rule for its path)" % rel)

    # sitemap.xml and robots.txt, generated from pages.json so they cannot
    # drift from the real page list the way a hand-kept sitemap does.
    if not dry:
        SITE = "https://northstarjazzworkshops.com"
        skip = {"/404", "/thank-you-form", "/thank-you-mms"}
        urls = sorted(p["path"] for p in pages.values() if p["path"] not in skip)
        today = datetime.date.today().isoformat()
        body = "\n".join(
            '  <url><loc>%s%s</loc><lastmod>%s</lastmod></url>'
            % (SITE, "" if u == "/" else u, today) for u in urls)
        with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as fh:
            fh.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                     + body + "\n</urlset>\n")
        # The thank-you pages and 404 stay out of search results.
        with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as fh:
            fh.write("User-agent: *\nAllow: /\n"
                     "Disallow: /thank-you-form\nDisallow: /thank-you-mms\n\n"
                     "Sitemap: %s/sitemap.xml\n" % SITE)
        print("     sitemap.xml  %d urls   robots.txt" % len(urls))

    # The staging deploy carries a site-wide noindex. Shipping that to
    # production would quietly delist the whole site, so say so every build.
    hpath = os.path.join(ROOT, "_headers")
    if os.path.exists(hpath) and "noindex" in read(hpath):
        print("\nNOTE  _headers keeps staging out of search. It only applies while the"
              "\n      publish dir is redesign/. Delete it when these files move to the"
              "\n      repo root at switchover. Netlify adds no noindex of its own.")

    print("\n%d page(s), %d problem(s)%s"
          % (len(pages), failed, "  [--check: nothing written]" if dry else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
