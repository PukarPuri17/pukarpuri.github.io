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
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'")


def t(s):
    """Escape content text; `code` spans are the only markup allowed."""
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(s, quote=False))


def a(s):
    return html.escape(s, quote=True)


def link(label, url, cls=''):
    c = f' class="{cls}"' if cls else ''
    return f'<a{c} href="{a(url)}">{t(label)}</a>'


def photo(name, priority=False, sizes='100vw'):
    """A decorative photo made by tools/photos.py: AVIF with WebP fallback, up to 2200 px wide."""
    w, h = PHOTOS[name]['size']  # of the 1400 px file
    widths = [x for x in (800, 1400, 2200) if (ROOT / f'img/photo/{name}-{x}.webp').exists()]
    srcset = lambda kind: ', '.join(f'/img/photo/{name}-{x}.{kind} {x}w' for x in widths)
    load = 'fetchpriority="high"' if priority else 'loading="lazy"'
    return (f'<picture><source type="image/avif" srcset="{srcset("avif")}" sizes="{sizes}">'
            f'<img src="/img/photo/{name}-1400.webp" srcset="{srcset("webp")}" sizes="{sizes}" '
            f'width="{w}" height="{h}" alt="" {load} decoding="async"></picture>')


def cover(p, alt=True):
    im = p['image']
    return (f'<img src="/{im["src"]}" width="{im["width"]}" height="{im["height"]}" alt="{a(im["alt"]) if alt else ""}" '
            f'loading="lazy" decoding="async">')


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
    who = ', '.join(f'{t(n)} ({l})' for n, l in authors)
    return (f'<footer class="foot"><div class="wrap foot-in"><p>&copy; {YEAR} {t(SITE["name"])}</p>'
            f'<p>Photographs by {who}, adapted. <a href="/credits.html">Photo credits and licences</a></p></div></footer>')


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
<script src="/site.js" defer></script>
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
    s = p['score']
    before = f'<s><span class="sr">from </span>{t(s["from"])}</s> <span class="sr">to </span>' if 'from' in s else ''
    return f'<p class="score">{before}<b>{t(s["to"])}</b> <span class="score-label">{t(s["label"])}</span></p>'


def result_row(p, level='h3'):
    return (f'<li class="row {p["line"]}"><div class="row-pic">{cover(p, alt=False)}</div><div class="row-name"><{level}><a href="/work/{p["slug"]}.html">{t(p["title"])}</a></{level}>'
            f'<p>{t(", ".join(p["stack"]))}</p></div>{score(p)}<span class="row-cue" aria-hidden="true">Case study</span></li>')


def passes():
    """Links between projects, readable from both ends: {slug: [(other slug, sentence)]}."""
    out = {p['slug']: [] for p in PROJECTS}
    for p in PROJECTS:
        for to, why in p['passes']:
            out[p['slug']].append((to, f'{p["short"]} {why}'))
            out[to].append((p['slug'], f'{p["short"]} {why}'))
    return out


def pitch():
    """The projects as a formation: one row per line of SITE['lines'], one marker per project."""
    links = passes()
    rows = ''
    for key, label in SITE['lines'].items():
        men = ''.join(f'<li><a class="man" href="#p-{p["slug"]}" data-slug="{p["slug"]}" data-roles="{" ".join(p["roles"])}" '
                      f'data-passes="{" ".join(o for o, _ in links[p["slug"]])}"><b>{t(p["badge"])}</b><span>{t(p["short"])}</span></a></li>'
                      for p in PROJECTS if p['line'] == key)
        rows += f'<div class="line {key}"><h3>{t(label)}</h3><ul>{men}</ul></div>'
    panels = ''
    for p in PROJECTS:
        told = ''.join(f'<li>{link(text, "#p-" + o)}</li>' for o, text in links[p['slug']])
        told = f'<ul class="told" aria-label="Connected projects">{told}</ul>' if told else ''
        url = f'/work/{p["slug"]}.html'
        panels += (f'<article class="panel {p["line"]}" id="p-{p["slug"]}"><a class="panel-pic" href="{url}" tabindex="-1" aria-hidden="true">{cover(p, alt=False)}</a>'
                   f'<div class="panel-in"><h3>{t(p["title"])}</h3>{score(p)}<p class="panel-sum">{t(p["summary"])}</p>'
                   f'<p class="actions"><a class="button" href="{url}">Read the case study</a>{link(*p["links"][0])}</p>{told}</div></article>')
    chips = '<button type="button" class="chip" aria-pressed="true" data-role="">All projects</button>' + ''.join(
        f'<button type="button" class="chip" aria-pressed="false" data-role="{s}">{t(r["label"])}</button>' for s, r in SITE['roles'].items())
    return f'''<div class="chips" role="group" aria-label="Show projects for a role" hidden>{chips}</div>
    <div class="game">
      <div class="pitch"><div class="grass" aria-hidden="true"><i class="half"></i><i class="circle"></i><i class="box far"></i><i class="box near"></i></div>
        <svg class="passes" aria-hidden="true"></svg>{rows}</div>
      <div class="panels">{panels}</div>
    </div>
    <p class="sr" role="status"></p>'''


CUPS = {  # drawn for this site; url(#gold) is the gradient in cabinet()
    'cup': '<path d="M34 26C8 22 10 60 42 62M86 26c26-4 24 34-8 36" fill="none" stroke="url(#gold)" stroke-width="6"/>'
           '<path d="M32 12h56v30c0 28-12 42-28 42S32 70 32 42z"/><path d="M55 82h10v20H55zM44 102h32l6 12H38z"/>',
    'plate': '<circle cx="60" cy="56" r="46"/><circle cx="60" cy="56" r="33" fill="none" stroke="#7a5a14" stroke-width="2.5"/>'
             '<path d="M60 34l6.5 13.500 14.500 2-10.500 10.500 2.500 15L60 68l-13 7 2.500-15L39 49.500l14.500-2z" fill="#7a5a14"/><path d="M42 102h36l6 12H36z"/>',
    'star': '<path d="M60 4l9 18 20 3-14.500 14 3.500 20L60 49.500 42 59l3.500-20L31 25l20-3z"/><path d="M54 56h12l5 46H49zM42 102h36l6 12H36z"/>',
}


def cabinet():
    items = ''
    for x in SITE['trophies']:
        won = f'<a href="/work/{x["project"]}.html">{t(x["won"])}</a>' if 'project' in x else t(x['won'])
        items += (f'<li><svg viewBox="0 0 120 132" aria-hidden="true"><g fill="url(#gold)">{CUPS[x["cup"]]}</g><path d="M28 114h64v16H28z" fill="#2a2018"/></svg>'
                  f'<div class="plaque"><h3>{won}</h3><p>{t(x["what"])}</p></div></li>')
    return ('<svg class="sr" aria-hidden="true"><linearGradient id="gold" x1="0" x2="1" y2=".3"><stop stop-color="#8f6a1c"/><stop offset=".3" stop-color="#ffe9a8"/>'
            f'<stop offset=".5" stop-color="#d9a93a"/><stop offset=".75" stop-color="#f6d77c"/><stop offset="1" stop-color="#7d5a14"/></linearGradient></svg><ul class="shelves">{items}</ul>')


def skills():
    groups = ''
    for g in SITE['skills']:
        items = ''
        for i in g['items']:
            hits = used_in([i])
            items += (f'<li><button type="button" class="seat" aria-pressed="false" data-in="{" ".join(p["slug"] for p in hits)}">{t(i)}</button></li>'
                      if hits else f'<li><span class="seat">{t(i)}</span></li>')
        groups += f'<div class="block"><h3>{t(g["group"])}</h3><ul>{items}</ul></div>'
    tiles = ''.join(f'<li data-slug="{p["slug"]}"><a href="/work/{p["slug"]}.html">{cover(p, alt=False)}<span>{t(p["short"])}</span></a></li>' for p in PROJECTS)
    return f'<div class="seats">{groups}</div><div class="tiles-in"><p class="tiles-say" role="status">Pick a skill to see where I used it.</p><ul class="tiles">{tiles}</ul></div>'


def exit_section():
    c = SITE['contact']
    links = [('Resume (PDF)', '/' + SITE['resume'])] + [tuple(l) for l in c['links']]
    items = ''.join(f'<li>{link(l, u)}</li>' for l, u in links)
    auth = f'<p class="auth">{t(c["work_authorization"])}</p>' if c.get('work_authorization') else ''
    return f'''<section id="contact" class="exit night" aria-labelledby="contact-h">
  <div class="backdrop" aria-hidden="true">{photo("tunnel")}</div>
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

NUMBER_WORDS = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()


def home():
    first, last = SITE['name'].split(' ', 1)
    n = len(PROJECTS)
    count = (NUMBER_WORDS[n] if n < len(NUMBER_WORDS) else str(n)).capitalize()
    journey = ''.join(f'<li><p class="year">{t(j["year"])}</p><div><h3>{t(j["what"])}</h3><p>{t(j["text"])}</p></div></li>'
                      for j in SITE['journey'])
    writing = ''.join(f'<li><h3>{link(w["title"], w["url"])}</h3><p class="kind">{t(w["kind"])}, {t(BY_SLUG[w["project"]]["title"])}</p>'
                      f'<p>{t(w["text"])}</p></li>' for w in SITE['writing'])
    body = f'''<section class="entrance night" aria-labelledby="name-h">
  <div class="entrance-photo" aria-hidden="true">{photo('stadium', priority=True)}</div>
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
  <button type="button" class="switch" aria-pressed="true" hidden>Floodlights</button>
</section>
<section id="work" class="work" aria-labelledby="work-h">
  <div class="wrap">
    <div class="head"><h2 id="work-h">Work</h2><p>{count} projects, set out by what they do. Pick one to see it, or a role to see the projects that fit. The number on each is its headline result.</p></div>
    {pitch()}
  </div>
</section>
<section id="journey" class="climb concourse" aria-labelledby="journey-h">
  <div class="climb-photo" aria-hidden="true">{photo('cibeles', sizes='130vw')}</div>
  <div class="climb-in"><h2 id="journey-h">Journey</h2><ol class="journey">{journey}</ol><p class="aside">{t(SITE["journey_note"])}</p></div>
</section>
<section class="cabinet" aria-labelledby="cabinet-h">
  <div class="wrap"><h2 id="cabinet-h">Trophy cabinet</h2>{cabinet()}</div>
</section>
<section id="skills" class="stand" aria-labelledby="skills-h">
  <div class="stand-photo" aria-hidden="true">{photo('stand')}</div>
  <div class="wrap"><h2 id="skills-h">Skills</h2><div class="stand-in">{skills()}</div></div>
</section>
<section id="writing" class="press concourse" aria-labelledby="writing-h">
  <div class="wrap press-in"><div><h2 id="writing-h">Writing</h2><div class="press-photo" aria-hidden="true">{photo('corner', sizes='(max-width: 52rem) 100vw, 60vw')}</div></div><ul class="writing">{writing}</ul></div>
</section>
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
    parts.append(f'<figure class="shot">{cover(p).replace('loading="lazy" ', '')}</figure>')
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
    body = f'''<section class="case-head night {p["line"]}" aria-labelledby="case-h">
  <div class="wrap case-head-in">
    <div>
      <p class="crumb"><a href="/#work">Work</a></p>
      <h1 id="case-h">{t(p["title"])}</h1>
      <p class="lead">{t(p["summary"])}</p>
      <p class="actions">{links}</p>
    </div>
    <div class="case-facts">{score(p)}<ul class="stack" aria-label="Built with">{stack}</ul></div>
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
    ps = sorted((p for p in PROJECTS if slug in p['roles']), key=lambda p: ((r['first'] + [p['slug']]).index(p['slug']), p['order']))
    assert [p['slug'] for p in ps[:len(r['first'])]] == r['first'], f'{slug}: first projects {r["first"]} not in role'
    assert (ROOT / r['pdf']).exists(), r['pdf']
    name = r['label'] if r['label'][:2].isupper() else r['label'].lower()
    others = ''.join(f'<li><a href="/{s}.html">{t(o["label"])}</a></li>' for s, o in SITE['roles'].items() if s != slug)
    body = f'''<section class="case-head night role-head" aria-labelledby="role-h">
  <div class="backdrop" aria-hidden="true">{photo("facade", priority=True)}</div>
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
  <p class="lead">The photographs come from Wikimedia Commons and Pexels under free licences. Each is changed for this site as listed below. The night view on the home page is a sunset photograph with the lights added. This site has no connection to the stadium or its club.</p></div>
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
        assert p['line'] in SITE['lines'], f'{p["slug"]}: unknown line'
        assert (ROOT / p['image']['src']).exists(), p['image']['src']
        pages[f'work/{p["slug"]}.html'] = case_page(p, i)
    for slug, r in SITE['roles'].items():
        pages[f'{slug}.html'] = role_page(slug, r)
    for x in SITE['trophies']:
        assert x.get('project', 'redis') in BY_SLUG, f'trophies: unknown project {x["project"]}'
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
