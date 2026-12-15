"""Builds every page of the site from content/site.json and content/projects.json.

    python build.py           write the pages
    python build.py --check   exit 1 if any page is out of date with content/ (run in CI)

All text from the content files is HTML-escaped; `backticks` become <code>. See docs/ARCHITECTURE.md.
"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parent
SITE = json.loads((ROOT / 'content' / 'site.json').read_text(encoding='utf-8'))
PROJECTS = sorted(json.loads((ROOT / 'content' / 'projects.json').read_text(encoding='utf-8')), key=lambda p: p['order'])
BY_SLUG = {p['slug']: p for p in PROJECTS}
PHOTOS = {p['file']: p for p in SITE['photos']}
YEAR = '2026'
AFTER_COLUMNS = {'After', 'This server', 'As shipped'}  # results columns shown as the improved value
CSP = ("default-src 'none'; style-src 'self'; font-src 'self'; img-src 'self'; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'")


def t(s):
    """Escape content text; `code` spans are the only markup allowed."""
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(s, quote=False))


def a(s):
    return html.escape(s, quote=True)


def link(label, url, cls=''):
    c = f' class="{cls}"' if cls else ''
    return f'<a{c} href="{a(url)}">{t(label)}</a>'


def photo(name, priority=False):
    """A decorative photo made by tools/photos.py: AVIF with WebP fallback, 800/1400/2200 px wide."""
    w, h = PHOTOS[name]['size']  # of the 1400 px file
    srcset = lambda kind: ', '.join(f'/img/photo/{name}-{x}.{kind} {x}w' for x in (800, 1400, 2200))
    load = 'fetchpriority="high"' if priority else 'loading="lazy"'
    return (f'<picture><source type="image/avif" srcset="{srcset("avif")}" sizes="100vw">'
            f'<img src="/img/photo/{name}-1400.webp" srcset="{srcset("webp")}" sizes="100vw" '
            f'width="{w}" height="{h}" alt="" {load} decoding="async"></picture>')


# ---------- page frame ----------

def resume_menu(current=None):
    cur = lambda s: ' aria-current="page"' if s == current else ''
    roles = ''.join(f'<li><a href="/{s}.html"{cur(s)}>{t(r["label"])}</a></li>' for s, r in SITE['roles'].items())
    return ('<details class="menu"><summary>Resumes</summary><ul>'
            f'<li class="menu-sep"><a href="/{SITE["resume"]}">General resume (PDF)</a></li>{roles}</ul></details>')


def header(current_role=None):
    nav = ''.join(f'<li><a href="/#{anchor}">{label}</a></li>' for label, anchor in SITE['nav'])
    return (f'<header class="top"><div class="wrap top-in">'
            f'<a class="mark" href="/">{t(SITE["mark"])}</a>'
            f'<nav class="nav" aria-label="Main"><ul>{nav}</ul></nav>'
            f'{resume_menu(current_role)}</div></header>')


def footer():
    authors = sorted({(p['author'].split(',')[0], p['license']) for p in SITE['photos']})
    who = ' and '.join(f'{t(n)} ({l})' for n, l in authors)
    return (f'<footer class="foot"><div class="wrap foot-in"><p>&copy; {YEAR} {t(SITE["name"])}</p>'
            f'<p>Stadium photographs by {who}, adapted. <a href="/credits.html">Photo credits and licences</a></p></div></footer>')


def page(path, title, description, body, current_role=None):
    url = SITE['url'] + ('' if path == 'index.html' else path)
    fonts = '\n'.join(f'<link rel="preload" href="/fonts/{f}" as="font" type="font/woff2" crossorigin>'
                      for f in ('BigShouldersDisplay-normal.woff2', 'InstrumentSans-normal.woff2'))
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<title>{t(title)}</title>
<meta name="description" content="{a(description)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{a(title)}">
<meta property="og:description" content="{a(description)}">
<meta property="og:image" content="{SITE['url']}share.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#15181a">
{fonts}
<link rel="stylesheet" href="/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{header(current_role)}
<main id="main">
{body}
</main>
{footer()}
</body>
</html>
'''


# ---------- components ----------

def score(p):
    s = p.get('score')
    if not s:
        return f'<p class="score score-none">{t(p["summary"])}</p>'
    before = f'<s><span class="sr">from </span>{t(s["from"])}</s> <span class="sr">to </span>' if 'from' in s else ''
    return f'<p class="score">{before}<b>{t(s["to"])}</b> <span class="score-label">{t(s["label"])}</span></p>'


def result_row(p, level='h3'):
    return (f'<li class="row"><div class="row-name"><{level}><a href="/work/{p["slug"]}.html">{t(p["title"])}</a></{level}>'
            f'<p>{t(", ".join(p["stack"]))}</p></div>{score(p)}<span class="row-cue" aria-hidden="true">Case study</span></li>')


def squad(projects, level='h3'):
    items = ''.join(f'<li><{level}><a href="/work/{p["slug"]}.html">{t(p["title"])}</a></{level}>'
                    f'<p>{t(", ".join(p["stack"][:4]))}</p></li>' for p in projects)
    return f'<ul class="squad">{items}</ul>'


def band(name, cls):
    return f'<div class="band {cls}" aria-hidden="true">{photo(name)}</div>'


def exit_section():
    c = SITE['contact']
    links = [('Resume (PDF)', '/' + SITE['resume'])] + [tuple(l) for l in c['links']]
    items = ''.join(f'<li>{link(l, u)}</li>' for l, u in links)
    auth = f'<p class="auth">{t(c["work_authorization"])}</p>' if c.get('work_authorization') else ''
    return f'''<section id="contact" class="exit night" aria-labelledby="contact-h">
  <div class="wrap exit-in">
    <div>
      <h2 id="contact-h">Contact</h2>
      <p class="exit-note">{t(c["note"])}</p>
      <a class="email" href="mailto:{a(c["email"])}">{t(c["email"])}</a>
    </div>
    <div class="exit-side">
      <ul class="exit-links">{items}</ul>
      <p class="based">Based in {t(c["based"])}.</p>{auth}
    </div>
  </div>
</section>'''


def used_in(items):
    """Projects whose stack, architecture or testing names any of the items (whole words)."""
    pat = re.compile(r'(?<![\w-])(' + '|'.join(re.escape(i) for i in items) + r')(?![\w-])')
    return [p for p in PROJECTS
            if pat.search(' '.join(p['stack'] + p['case'].get('architecture', []) + p['case'].get('testing', [])))]


# ---------- pages ----------

def home():
    featured = [p for p in PROJECTS if p['featured']]
    rest = [p for p in PROJECTS if not p['featured']]
    first, last = SITE['name'].split(' ', 1)
    journey = ''.join(f'<li><p class="when">{t(j["when"])}</p><div><h3>{t(j["what"])}</h3><p>{t(j["text"])}</p></div></li>'
                      for j in SITE['journey'])
    skills = ''
    for g in SITE['skills']:
        hits = used_in(g['items'])
        if len(hits) > len(PROJECTS) // 2:  # a line naming most projects says nothing
            hits = []
        seen = (f'<p class="seen">Used in {", ".join(link(p["title"], "/work/" + p["slug"] + ".html") for p in hits)}</p>'
                if hits else '')
        skills += f'<div class="skill"><h3>{t(g["group"])}</h3><p class="items">{t(", ".join(g["items"]))}</p>{seen}</div>'
    writing = ''.join(f'<li><h3>{link(w["title"], w["url"])}</h3><p class="kind">{t(w["kind"])}, {t(BY_SLUG[w["project"]]["title"])}</p>'
                      f'<p>{t(w["text"])}</p></li>' for w in SITE['writing'])
    body = f'''<section class="entrance night" aria-labelledby="name-h">
  <div class="entrance-photo" aria-hidden="true">{photo('facade', priority=True)}</div>
  <div class="wrap entrance-in">
    <div class="entrance-main">
      <h1 id="name-h" class="name"><span>{t(first)}</span> <span>{t(last)}</span></h1>
      <p class="role-line">{t(SITE["role_line"])}</p>
    </div>
    <div class="entrance-side">
      <p>{t(SITE["intro"])}</p>
      <p class="actions"><a class="button" href="#work">See the work</a><a href="/{SITE["resume"]}">Resume (PDF)</a></p>
    </div>
  </div>
</section>
<section id="work" class="board night" aria-labelledby="work-h">
  <div class="wrap">
    <div class="head"><h2 id="work-h">Work</h2><p>Each project with the number that tells its story. Every figure comes from the project's own README, linked on its page.</p></div>
    <ul class="rows">{"".join(result_row(p) for p in featured)}</ul>
    <h3 class="squad-h">More projects</h3>
    {squad(rest, 'h4')}
  </div>
</section>
{band('roof', 'band-roof')}
<div class="concourse">
<section id="journey" aria-labelledby="journey-h">
  <div class="wrap split"><h2 id="journey-h">Journey</h2><ol class="journey">{journey}</ol></div>
</section>
<section id="skills" aria-labelledby="skills-h">
  <div class="wrap split"><h2 id="skills-h">Skills</h2><div class="skills">{skills}</div></div>
</section>
<section id="writing" aria-labelledby="writing-h">
  <div class="wrap split"><h2 id="writing-h">Writing</h2><ul class="writing">{writing}</ul></div>
</section>
</div>
{band('tiers', 'band-tiers')}
{exit_section()}'''
    return page('index.html', SITE['title'], SITE['description'], body)


def table(r):
    after = len(r['head']) - 1 if r['head'][-1] in AFTER_COLUMNS else -1
    head = ''.join(f'<th scope="col"{" class=num" if i else ""}>{t(h)}</th>' for i, h in enumerate(r['head']))
    rows = ''
    for row in r['rows']:
        cells = ''.join(f'<td class="num{" after" if i == after else ""}">{t(c)}</td>' for i, c in enumerate(row) if i)
        rows += f'<tr><th scope="row">{t(row[0])}</th>{cells}</tr>'
    return f'<div class="table"><table><caption>{t(r["caption"])}</caption><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def case_page(p, i):
    c = p['case']
    sec = lambda title, inner: f'<section class="case-sec"><h2>{title}</h2><div>{inner}</div></section>'
    ul = lambda xs: '<ul>' + ''.join(f'<li>{t(x)}</li>' for x in xs) + '</ul>'
    dl = lambda xs: '<dl>' + ''.join(f'<div><dt>{t(x["title"])}</dt><dd>{t(x["text"])}</dd></div>' for x in xs) + '</dl>'
    parts = []
    if p.get('image'):
        im = p['image']
        parts.append(f'<figure class="shot"><img src="/{im["src"]}" width="{im["width"]}" height="{im["height"]}" alt="{a(im["alt"])}" decoding="async"></figure>')
    parts.append(f'<div class="brief"><section class="case-sec"><h2>The problem</h2><p>{t(c["problem"])}</p></section>'
                 f'<section class="case-sec"><h2>The goal</h2><p>{t(c["goal"])}</p></section></div>')
    for key, title, fn in (('architecture', 'How it\'s built', ul), ('decisions', 'Decisions', dl),
                           ('challenges', t(c.get('challenges_title', 'Challenges')), dl), ('testing', 'Testing', ul)):
        if c.get(key):
            parts.append(sec(title, fn(c[key])))
    if c.get('results'):
        parts.append(sec('Results', ''.join(table(r) for r in c['results'])))
    if c.get('limits'):
        parts.append(sec('Limits', ul(c['limits'])))
    sources = ', '.join(link(l, u) for l, u in p['sources'])
    parts.append(f'<p class="sources">Every number on this page comes from the project\'s own documents: {sources}.</p>')
    nxt = PROJECTS[(i + 1) % len(PROJECTS)]
    links = ''.join(link(l, u, 'button' if n == 0 else '') for n, (l, u) in enumerate(p['links']))
    stack = ''.join(f'<li>{t(s)}</li>' for s in p['stack'])
    body = f'''<section class="case-head night" aria-labelledby="case-h">
  <div class="wrap case-head-in">
    <div>
      <p class="crumb"><a href="/#work">Work</a></p>
      <h1 id="case-h">{t(p["title"])}</h1>
      <p class="lead">{t(p["summary"])}</p>
      <p class="actions">{links}</p>
    </div>
    <div class="case-facts">{score(p) if p.get("score") else ""}<ul class="stack" aria-label="Built with">{stack}</ul></div>
  </div>
</section>
<div class="concourse case-body">
  <div class="wrap">
    {"".join(parts)}
    <p class="next">Next project: <a href="/work/{nxt["slug"]}.html">{t(nxt["title"])}</a></p>
  </div>
</div>
{exit_section()}'''
    return page(f'work/{p["slug"]}.html', f'{p["title"]}: case study by {SITE["name"]}', p['summary'], body)


def role_page(slug, r):
    ps = sorted((p for p in PROJECTS if slug in p['roles']), key=lambda p: (p['slug'] != r['first'], p['order']))
    assert ps and ps[0]['slug'] == r['first'], f'{slug}: first project {r["first"]} not in role'
    assert (ROOT / r['pdf']).exists(), r['pdf']
    name = r['label'] if r['label'][:2].isupper() else r['label'].lower()
    others = ''.join(f'<li><a href="/{s}.html">{t(o["label"])}</a></li>' for s, o in SITE['roles'].items() if s != slug)
    body = f'''<section class="case-head night" aria-labelledby="role-h">
  <div class="wrap">
    <p class="crumb"><a href="/">{t(SITE["name"])}</a></p>
    <h1 id="role-h">{t(r["h1"])}</h1>
    <p class="lead">{t(r["lead"])}</p>
    <p class="actions"><a class="button" href="/{r["pdf"]}">Download my {t(name)} resume</a><a href="mailto:{a(SITE["contact"]["email"])}">{t(SITE["contact"]["email"])}</a></p>
  </div>
</section>
<section class="board night" aria-label="Projects">
  <div class="wrap">
    <ul class="rows">{"".join(result_row(p, 'h2') for p in ps)}</ul>
    <nav class="others" aria-label="Other roles"><p>Other roles</p><ul>{others}</ul></nav>
  </div>
</section>
{exit_section()}'''
    return page(f'{slug}.html', f'{SITE["name"]}: {name} portfolio', r['lead'], body, slug)


def credits_page():
    rows = ''.join(f'''<li><h2>{t(p["shows"])}</h2><dl>
  <div><dt>Original</dt><dd>{link(p["title"], p["source"])}</dd></div>
  <div><dt>Photographer</dt><dd>{t(p["author"])}</dd></div>
  <div><dt>Licence</dt><dd>{link(p["license"], p["license_url"])}</dd></div>
  <div><dt>Changes</dt><dd>{t(p["changes"])}</dd></div></dl></li>''' for p in SITE['photos'])
    body = f'''<section class="case-head night" aria-labelledby="credits-h">
  <div class="wrap"><h1 id="credits-h">Photo credits and licences</h1>
  <p class="lead">The stadium photographs come from Wikimedia Commons under Creative Commons licences. Each is cropped and toned for this site; no club marks are shown.</p></div>
</section>
<div class="concourse case-body"><div class="wrap">
  <ul class="credits">{rows}</ul>
  <section class="case-sec"><h2>Typefaces</h2><p>Big Shoulders Display and Instrument Sans, both under the SIL Open Font License 1.1, served from this site.</p></section>
  <section class="case-sec"><h2>Everything else</h2><p>Project screenshots and all text are my own. The site has no tracking and loads nothing from other servers.</p></section>
</div></div>'''
    return page('credits.html', f'Photo credits: {SITE["name"]}', 'Credits and licences for the photographs and typefaces on this site.', body)


def not_found():
    body = '''<section class="case-head night lost" aria-labelledby="lost-h">
  <div class="wrap"><h1 id="lost-h">This page isn't here</h1>
  <p class="lead">The link may be old, or the address mistyped.</p>
  <p class="actions"><a class="button" href="/">Go to the home page</a><a href="/#work">See the work</a></p></div>
</section>'''
    return page('404.html', f'Page not found: {SITE["name"]}', 'This page does not exist.', body)


def build():
    pages = {'index.html': home(), 'credits.html': credits_page(), '404.html': not_found()}
    for i, p in enumerate(PROJECTS):
        assert set(p['roles']) <= set(SITE['roles']), f'{p["slug"]}: unknown role'
        pages[f'work/{p["slug"]}.html'] = case_page(p, i)
    for slug, r in SITE['roles'].items():
        pages[f'{slug}.html'] = role_page(slug, r)
    for w in SITE['writing']:
        assert w['project'] in BY_SLUG, f'writing: unknown project {w["project"]}'
    urls = ''.join(f'<url><loc>{SITE["url"]}{"" if k == "index.html" else k}</loc></url>' for k in pages if k != '404.html')
    pages['sitemap.xml'] = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'
    pages['robots.txt'] = f'User-agent: *\nAllow: /\nSitemap: {SITE["url"]}sitemap.xml\n'
    return pages


if __name__ == '__main__':
    pages = build()
    stale = [k for k, v in pages.items() if not (ROOT / k).exists() or (ROOT / k).read_text(encoding='utf-8') != v]
    if '--check' in sys.argv:
        print('out of date: ' + ', '.join(stale) if stale else 'all pages up to date')
        sys.exit(1 if stale else 0)
    for k in stale:
        (ROOT / k).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / k).write_text(pages[k], encoding='utf-8', newline='\n')
    print(f'{len(pages)} pages, {len(stale)} written')
