"""Checks every generated page. Run in CI after `python build.py --check`.

    python tools/check.py              local links, anchors, images, headings, privacy
    python tools/check.py --external   also requests every external link once

Exits 1 on any problem and prints each one.
"""
import html.parser
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = sorted(p for p in ROOT.glob('*.html')) + sorted(ROOT.glob('work/*.html'))
FORBIDDEN = re.compile(r'\b(claude|anthropic)\b|\(\d{3}\)\s?\d{3}-\d{4}|\b\d{3}[-.]\d{3}[-.]\d{4}\b', re.I)


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.imgs, self.h1 = [], [], [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        for k in ('href', 'src'):
            if a.get(k):
                self.refs.append(a[k])
        if a.get('srcset'):
            self.refs += [s.strip().split(' ')[0] for s in a['srcset'].split(',')]
        if tag == 'img':
            self.imgs.append(a)
        self.h1 += tag == 'h1'


def parse(path):
    p = Page()
    p.feed(path.read_text(encoding='utf-8'))
    return p


def main():
    problems, external = [], set()
    parsed = {p: parse(p) for p in PAGES}
    for path, p in parsed.items():
        name = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding='utf-8')
        if FORBIDDEN.search(text):
            problems.append(f'{name}: forbidden text {FORBIDDEN.search(text).group(0)!r}')
        if p.h1 != 1:
            problems.append(f'{name}: {p.h1} h1 elements')
        dup = {i for i in p.ids if p.ids.count(i) > 1}
        if dup:
            problems.append(f'{name}: duplicate ids {sorted(dup)}')
        for img in p.imgs:
            if 'alt' not in img or not img.get('width') or not img.get('height'):
                problems.append(f'{name}: img {img.get("src")} needs alt, width and height')
        for ref in p.refs:
            if ref.startswith(('http://', 'https://')):
                external.add(ref)
                continue
            if ref.startswith('mailto:'):
                continue
            target, _, frag = ref.partition('#')
            if not target:
                file = path
            else:
                assert target.startswith('/'), f'{name}: relative link {ref}; links are root-relative'
                file = ROOT / (target.lstrip('/') or 'index.html')
            if not file.exists():
                problems.append(f'{name}: broken link {ref}')
            elif frag and file.suffix == '.html' and frag not in parsed.get(file, parse(file)).ids:
                problems.append(f'{name}: missing anchor {ref}')
    if '--external' in sys.argv:
        for url in sorted(external):
            req = urllib.request.Request(url, headers={'User-Agent': 'portfolio-link-check'})
            try:
                urllib.request.urlopen(req, timeout=20).close()
            except Exception as e:  # report every failure, keep checking the rest
                problems.append(f'external {url}: {e}')
    print('\n'.join(problems) or f'{len(PAGES)} pages OK' + (f', {len(external)} external links OK' if '--external' in sys.argv else ''))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
