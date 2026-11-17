#!/usr/bin/env python3
"""Incrementally update the podcast library from Spreaker show 5835231.

Unlike generate.py (which rebuilds docs/ from the current RSS feed and would
drop older episodes that have moved to other Elite Consulting shows, or that
have rotated out of Spreaker's ~162-item public feed), this script only adds
missing episodes and never deletes existing books or pages.

It produces the same markup as generate.py.

Usage (from the repository root):
  python3 scripts/update.py
      Add SSW episodes published after the newest episode already on the site.
  python3 scripts/update.py --all-missing
      Also add older SSW-feed episodes that are not on the site yet.

Safe to re-run; already published episode IDs are skipped.
"""
from __future__ import annotations

import argparse
import datetime
import email.utils
import json
import os
import re
import sys
import urllib.request
from collections import OrderedDict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)

from generate import (  # noqa: E402
    APPLE,
    E,
    FEED,
    HAKANAI_SITE_KEY,
    SHOW,
    SITE,
    SPOTIFY,
    SPREAKER,
    about,
    apple_search,
    author_of,
    book_title,
    chapters,
    fetch,
    fmt_desc,
    hms,
    iso_dur,
    page,
    slugify,
)
from group import bookkey, load  # noqa: E402
from summaries import S  # noqa: E402

OUT = os.path.join(HERE, "docs")
API_EPISODES = "https://api.spreaker.com/v2/shows/5835231/episodes?limit=100"


def http_json(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 EliteConsultingPodcastUpdate/1.0"}
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def site_episode_ids():
    ids = set()
    books = os.path.join(OUT, "books")
    for slug in os.listdir(books):
        path = os.path.join(books, slug, "index.html")
        if not os.path.isfile(path):
            continue
        text = open(path, encoding="utf-8").read()
        ids.update(re.findall(r"episode_id=(\d+)", text))
    return ids


def html_unescape(s):
    import html as html_mod
    return html_mod.unescape(s)


def parse_existing_books():
    """Map bookkey of each existing episode title to that book page."""
    by_key = {}
    books = os.path.join(OUT, "books")
    for slug in os.listdir(books):
        path = os.path.join(books, slug, "index.html")
        if not os.path.isfile(path):
            continue
        text = open(path, encoding="utf-8").read()
        h1 = re.search(r"<h1>(.*?)</h1>", text, re.S)
        by = re.search(r'<p class="by">by (.*?) · (\d+) episode', text)
        img = re.search(r'<img class="cover" src="([^"]+)"', text)
        titles = [html_unescape(t) for t in re.findall(
            r'<section class="part" id="part-\d+"><h3>(.*?)</h3>', text)]
        ids = list(dict.fromkeys(re.findall(r"episode_id=(\d+)", text)))
        dates = re.findall(r'"datePublished": "(\d{4}-\d{2}-\d{2})"', text)
        title = html_unescape(re.sub(r"<[^>]+>", "", h1.group(1))) if h1 else slug
        author = html_unescape(by.group(1)) if by else "Various"
        n = int(by.group(2)) if by else len(ids)
        rec = dict(slug=slug, title=title, author=author, path=path, n=n, ids=ids,
                   dates=dates, img=img.group(1) if img else "", titles=titles, html=text)
        for t in titles:
            by_key.setdefault(bookkey(t), rec)
    return by_key


def part_html(e, index, apple_url):
    chs = chapters(e["desc"])
    ch_html = "".join(f"<li><time>{a}</time>{E(b)}</li>" for a, b in chs)
    pl = (
        f'<iframe loading="lazy" title="{E(e["title"])}" '
        f'src="https://widget.spreaker.com/player?episode_id={e["id"]}&amp;theme=dark" '
        f'allow="autoplay"></iframe>'
    )
    if apple_url:
        apple_btn = f"<a class=btn href={E(apple_url)!r}>Apple Podcasts</a>"
    else:
        apple_btn = f"<a class=btn href={APPLE!r}>Apple Podcasts</a>"
    links = (
        f'<div class="btns light" style="justify-content:flex-start">{apple_btn}'
        f'<a class="btn" href="{SPOTIFY}">Spotify</a>'
        f'<a class="btn" href="{E(e["link"] or SPREAKER)}">Spreaker</a></div>'
    )
    ch_block = f'<h3>Chapters</h3><ol class="ch">{ch_html}</ol>' if chs else ""
    dh = fmt_desc(e["desc"])
    desc_block = (
        f'<details class="desc" open><summary>Episode description</summary>{dh}</details>'
        if dh else ""
    )
    return (
        f'<section class="part" id="part-{index}"><h3>{E(e["title"])}</h3>'
        f'<p class="by">{hms(e["dur"])}</p>{pl}{links}{ch_block}{desc_block}</section>'
    )


def ld_episode(e, slug, index, apple_url):
    return {
        "@type": "PodcastEpisode",
        "name": e["title"],
        "url": SITE + f"/books/{slug}/#part-{index}",
        "datePublished": email.utils.parsedate_to_datetime(e["date"]).date().isoformat(),
        "timeRequired": iso_dur(e["dur"]),
        "associatedMedia": {
            "@type": "MediaObject",
            "embedUrl": f"https://widget.spreaker.com/player?episode_id={e['id']}",
        },
        "partOfSeries": {"@type": "PodcastSeries", "name": SHOW, "url": SITE + "/"},
        "sameAs": [x for x in [apple_url, e["link"]] if x],
    }


def sort_eps(lst):
    def key(e):
        m = re.search(r"(?:DOGMA OF FREEMASONRY|Freemasonry)\s*[-–]\s*(\d+)", e["title"])
        dogma = int(m.group(1)) if m else 0
        m2 = re.search(r"(\d+)\.(\d)", e["title"])
        dec = float(m2.group(0)) if m2 else 0
        return (dogma, dec, email.utils.parsedate_to_datetime(e["date"]))
    return sorted(lst, key=key)


def write_new_book(key, lst, apple):
    lst = sort_eps(lst)
    first = lst[0]
    title = book_title(key, first["title"])
    author = author_of(key, first["title"], first["desc"])
    slug = slugify(title + " " + author.split()[-1])
    used = set(os.listdir(os.path.join(OUT, "books")))
    base = slug
    while slug in used:
        slug = base + "-2"
        base = slug
    img = first["img"] or (SITE + "/assets/logo-512.jpg")
    summ = S.get(key)
    intro = summ[0][0] if summ else (about(first["desc"], 1) or [title])[0]
    mdesc = (f"Listen free to the full audiobook reading of {title} by {author}. " + intro)[:300].rsplit(" ", 1)[0] + "\u2026"
    parts = []
    ld_eps = []
    for i, e in enumerate(lst):
        am = apple.get(e["guid"]) or apple_search(e)
        parts.append(part_html(e, i + 1, am))
        ld_eps.append(ld_episode(e, slug, i + 1, am))
    if summ:
        sm = (
            "<h2>Summary</h2>" + "".join(f"<p>{E(p)}</p>" for p in summ[0])
            + '<h2>Key ideas</h2><ul class="ideas">'
            + "".join(f"<li>{E(x)}</li>" for x in summ[1]) + "</ul>"
        )
    else:
        sm = ""
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Book", "name": title, "author": {"@type": "Person", "name": author},
         "inLanguage": "en", "image": img, "url": SITE + f"/books/{slug}/", "description": mdesc},
        *ld_eps,
    ]}
    listen = "Listen" if len(lst) == 1 else "Listen \u2013 all parts"
    crumb = "\u203a"
    body = (
        f'<main class="wrap"><p class="crumb"><a href="/">Library</a> {crumb} '
        f'<a href="/#{slugify(author)}">{E(author)}</a></p><article>\n'
        f'<img class="cover" src="{E(img)}" alt="{E(title)} cover" width="180" height="180" loading="lazy">\n'
        f'<h1>{E(title)}</h1><p class="by">by {E(author)} \u00b7 {len(lst)} episode{"s" if len(lst) != 1 else ""} \u00b7 full audiobook reading</p>\n'
        f'<div class="btns light" style="justify-content:flex-start"><a class="btn" href="#part-1">\u25b6 Listen now</a></div>\n'
        f'{sm}<h2>{listen}</h2>{"".join(parts)}'
        f'<section id="comments" style="margin-top:2.5em"><h2>Kommentare / Comments</h2>'
        f'<p style="opacity:.8">Fragen oder Gedanken zu diesem Buch? Schreib uns hier \u2014 nur ein Name n\u00f6tig, kein Konto. \u00b7 Questions or thoughts? Leave a comment \u2014 just a name, no account.</p>'
        f'<div id="hakanai-connect"></div><script async src="https://connect.hakanai.io/embed.js" '
        f'data-key="{E(HAKANAI_SITE_KEY)}" data-page-id="{slug}" data-theme="dark" data-locale="en"></script>'
        f'</section></article></main>'
    )
    os.makedirs(os.path.join(OUT, "books", slug), exist_ok=True)
    open(os.path.join(OUT, "books", slug, "index.html"), "w", encoding="utf-8").write(
        page(f"{title} \u2013 {author} | Full Audiobook Podcast", mdesc, f"/books/{slug}/", body, img, ld)
    )
    return dict(title=title, author=author, slug=slug, img=img, n=len(lst),
                date=max(email.utils.parsedate_to_datetime(x["date"]) for x in lst))


def append_to_book(rec, lst, apple):
    """Append new episodes to an existing book page, leaving existing parts untouched."""
    text = rec["html"]
    start = rec["n"]
    new_n = rec["n"] + len(lst)
    text = re.sub(
        r'(<p class="by">by .*? \u00b7 )\d+ episodes?( \u00b7 full audiobook reading</p>)',
        rf"\g<1>{new_n} episode{'s' if new_n != 1 else ''}\2",
        text,
        count=1,
    )
    if new_n > 1:
        text = text.replace("<h2>Listen</h2>", "<h2>Listen \u2013 all parts</h2>")
    parts = []
    ld_eps = []
    for i, e in enumerate(lst, start=start + 1):
        am = apple.get(e["guid"]) or apple_search(e)
        parts.append(part_html(e, i, am))
        ld_eps.append(ld_episode(e, rec["slug"], i, am))
    comment = '<section id="comments"'
    if comment not in text:
        raise SystemExit(f"Cannot find comments section in {rec['slug']}")
    text = text.replace(comment, "".join(parts) + comment, 1)
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
    if m:
        data = json.loads(m.group(1))
        if isinstance(data, dict) and "@graph" in data:
            data["@graph"].extend(ld_eps)
        elif isinstance(data, list):
            data.extend(ld_eps)
        else:
            data = {"@context": "https://schema.org", "@graph": [data, *ld_eps]}
        new_ld = json.dumps(data, ensure_ascii=False)
        text = text[: m.start(1)] + new_ld + text[m.end(1) :]
    open(rec["path"], "w", encoding="utf-8").write(text)
    rec["html"] = text
    rec["n"] = new_n
    rec["ids"].extend(e["id"] for e in lst)
    return rec


def parse_entries_from_docs():
    entries = []
    books = os.path.join(OUT, "books")
    for slug in os.listdir(books):
        path = os.path.join(books, slug, "index.html")
        if not os.path.isfile(path):
            continue
        text = open(path, encoding="utf-8").read()
        h1 = re.search(r"<h1>(.*?)</h1>", text, re.S)
        by = re.search(r'<p class="by">by (.*?) \u00b7 (\d+) episode', text)
        img = re.search(r'<img class="cover" src="([^"]+)"', text)
        dates = re.findall(r'"datePublished": "(\d{4}-\d{2}-\d{2})"', text)
        if not (h1 and by and dates):
            print("skip incomplete page", slug)
            continue
        title = html_unescape(re.sub(r"<[^>]+>", "", h1.group(1)))
        author = html_unescape(by.group(1))
        n = int(by.group(2))
        last = max(datetime.date.fromisoformat(d) for d in dates)
        entries.append(dict(
            title=title, author=author, slug=slug,
            img=img.group(1) if img else SITE + "/assets/logo-512.jpg",
            n=n,
            date=datetime.datetime(last.year, last.month, last.day, tzinfo=datetime.timezone.utc),
        ))
    return entries


def rebuild_index(entries):
    logo = SITE + "/assets/logo-512.jpg"
    byA = OrderedDict()
    for a in sorted({x["author"] for x in entries}, key=lambda a: (-sum(1 for x in entries if x["author"] == a), a)):
        byA[a] = sorted([x for x in entries if x["author"] == a], key=lambda x: x["title"])
    nav = "".join(f'<li><a href="#{slugify(a)}">{E(a)}</a> ({len(v)})</li>' for a, v in byA.items())
    grids = "".join(
        f'<h2 class="author" id="{slugify(a)}">{E(a)}</h2><div class="grid">'
        + "".join(
            f'<a class="card" href="/books/{x["slug"]}/"><img src="{E(x["img"])}" alt="" width="64" height="64" loading="lazy"><div><b>{E(x["title"])}</b><span>{x["n"]} episode{"s" if x["n"] != 1 else ""}</span></div></a>'
            for x in v
        )
        + "</div>"
        for a, v in byA.items()
    )
    latest = sorted(entries, key=lambda x: x["date"], reverse=True)[:6]
    lat = (
        '<h2 class="author">Latest additions</h2><div class="grid">'
        + "".join(
            f'<a class="card" href="/books/{x["slug"]}/"><img src="{E(x["img"])}" alt="" width="64" height="64" loading="lazy"><div><b>{E(x["title"])}</b><span>{E(x["author"])}</span></div></a>'
            for x in latest
        )
        + "</div>"
    )
    n_eps = sum(x["n"] for x in entries)
    body = (
        '<section class="hero"><img src="/assets/logo-512.jpg" alt="Elite Consulting crest" width="200" height="200"><h1>Secrets of Success &amp; Wealth</h1>\n'
        f'<p><em>Hidden Laws of Money, Power &amp; Success</em></p><p>Complete, unabridged readings of the timeless classics on success, wealth, mindset and power \u2013 Napoleon Hill, James Allen, Orison Swett Marden, William Walker Atkinson, Neville Goddard, Carnegie, Ford and many more. {len(entries)} books, {n_eps} episodes, free to listen.</p>\n'
        f'<div class="btns"><a class="btn solid" href="{APPLE}">Apple Podcasts</a><a class="btn" href="{SPOTIFY}">Spotify</a><a class="btn" href="{SPREAKER}">Spreaker</a></div></section>\n'
        f'<main class="wrap">{lat}<h2 class="author">Authors</h2><ul class="toc">{nav}</ul>{grids}</main>'
    )
    ld = {
        "@context": "https://schema.org",
        "@type": "PodcastSeries",
        "name": SHOW,
        "url": SITE + "/",
        "image": logo,
        "author": {"@type": "Organization", "name": "Elite Consulting", "url": "https://www.eliteconsult.eu"},
        "webFeed": FEED,
        "sameAs": [APPLE, SPOTIFY, SPREAKER],
    }
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
        page(
            "Secrets of Success & Wealth \u2013 Free Full Audiobooks of Success Classics | Elite Consulting",
            "Free full audiobook readings of the great success and wealth classics: Think and Grow Rich, As a Man Thinketh, The Science of Getting Rich and "
            + str(len(entries))
            + " more books, with summaries and chapter lists.",
            "/",
            body,
            logo,
            ld,
        )
    )
    today = datetime.date.today().isoformat()
    new_map = {SITE + "/": today}
    new_map.update({SITE + f"/books/{x['slug']}/": x["date"].date().isoformat() for x in entries})
    path = os.path.join(OUT, "sitemap.xml")
    ordered = []
    seen = set()
    if os.path.isfile(path):
        prev = open(path, encoding="utf-8").read()
        for loc, mod in re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", prev):
            ordered.append((loc, new_map.get(loc, mod)))
            seen.add(loc)
    if SITE + "/" not in seen:
        ordered.insert(0, (SITE + "/", today))
        seen.add(SITE + "/")
    for loc, mod in new_map.items():
        if loc not in seen:
            ordered.append((loc, mod))
            seen.add(loc)
    sm = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{loc}</loc><lastmod>{mod}</lastmod></url>\n" for loc, mod in ordered)
        + "</urlset>\n"
    )
    open(path, "w", encoding="utf-8").write(sm)
    return n_eps


def load_apple():
    apple_path = os.path.join(HERE, "apple.json")
    fetch("https://itunes.apple.com/lookup?id=1797271143&entity=podcastEpisode&limit=300", apple_path)
    try:
        results = json.load(open(apple_path))["results"]
    except Exception as ex:
        print("apple lookup unreadable", ex)
        return {}
    return {
        r.get("episodeGuid"): r["trackViewUrl"].split("&uo")[0].split("?uo")[0]
        for r in results
        if r.get("wrapperType") == "podcastEpisode" and r.get("episodeGuid")
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all-missing", action="store_true",
                    help="Also add older SSW-feed episodes that are not yet on the site")
    args = ap.parse_args()

    fetch(FEED, os.path.join(HERE, "feed.xml"))
    feed_eps = load(os.path.join(HERE, "feed.xml"))
    on_site = site_episode_ids()
    print(f"Site already has {len(on_site)} unique episode IDs; RSS currently lists {len(feed_eps)}.")

    dated = []
    for e in feed_eps:
        dt = email.utils.parsedate_to_datetime(e["date"])
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        dated.append((dt, e))
    newest_on_site = None
    for dt, e in dated:
        if e["id"] in on_site:
            if newest_on_site is None or dt > newest_on_site:
                newest_on_site = dt
    print("Newest episode already on the site:", newest_on_site.isoformat() if newest_on_site else "(none)")

    missing = []
    skipped_old = []
    for dt, e in dated:
        if e["id"] in on_site:
            continue
        if not args.all_missing and newest_on_site is not None and dt <= newest_on_site:
            skipped_old.append(e)
            continue
        missing.append(e)

    if skipped_old:
        print(f"Skipping {len(skipped_old)} older RSS episodes not on the site (use --all-missing to add them):")
        for e in skipped_old:
            print("  ", e["date"], e["id"], e["title"][:90])

    if not missing:
        print("No new episodes to add.")
        return 0

    print(f"Adding {len(missing)} new episode(s):")
    for e in missing:
        print("  ", e["date"], e["id"], e["title"][:90])

    apple = load_apple()
    by_key = parse_existing_books()

    groups = OrderedDict()
    for e in missing:
        groups.setdefault(e["key"], []).append(e)

    added_new_books = []
    updated_books = []
    for key, lst in groups.items():
        lst = sort_eps(lst)
        rec = by_key.get(key)
        if rec:
            print(f"Appending {len(lst)} episode(s) to existing book {rec['slug']} ({rec['title']})")
            append_to_book(rec, lst, apple)
            updated_books.append((rec["title"], len(lst)))
        else:
            print(f"Creating new book for key {key!r} with {len(lst)} episode(s)")
            meta = write_new_book(key, lst, apple)
            added_new_books.append((meta["title"], meta["author"], meta["slug"], len(lst)))
            by_key[key] = dict(slug=meta["slug"], title=meta["title"])

    entries = parse_entries_from_docs()
    n_eps = rebuild_index(entries)
    print(json.dumps({
        "books": len(entries),
        "episodes": n_eps,
        "new_books": [{"title": t, "author": a, "slug": s, "episodes": n} for t, a, s, n in added_new_books],
        "updated_books": [{"title": t, "episodes_added": n} for t, n in updated_books],
        "episodes_added": len(missing),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
