"""Builds the home page's "More projects" list and one page per role from cards/*.html.

Add a project: write cards/<id>.html whose first line is `<!-- roles: home data-analyst ... -->`,
then run `python build_roles.py`. Role slugs are the keys of ROLES; `home` puts it on index.html.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).parent

# slug: (label, h1, lead, resume pdf). Card order on each page = order in ORDER.
ROLES = {
    'software': ('Software engineer', 'Software engineering projects',
                 'Full-stack Java and React, a Redis-compatible server, and the tests behind them, each measured.',
                 'resumes/Pukar_Puri_Resume_Software_Engineer.pdf'),
    'data-analyst': ('Data analyst', 'Data analysis projects',
                     'SQL, Power BI, Excel and Tableau on real data, written up as findings a manager can act on.',
                     'resumes/Pukar_Puri_Resume_Data_Analyst.pdf'),
    'data-engineer': ('Data engineer', 'Data engineering projects',
                      'Tested pipelines from raw files to a warehouse: 119,207 Department of Labor filings cleaned with SQL in DuckDB.',
                      'resumes/Pukar_Puri_Resume_Data_Engineer.pdf'),
    'qa': ('QA engineer', 'QA and test automation projects',
           'Black-box test automation: 73 API, security and Playwright tests that found 3 real bugs.',
           'resumes/Pukar_Puri_Resume_QA_Test_Automation.pdf'),
    'it-support': ('IT support', 'IT support projects',
                   'A Windows Server domain built from scripts, with PowerShell helpdesk runbooks that pass 15 of 15 checks.',
                   'resumes/Pukar_Puri_Resume_IT_Support.pdf'),
}
ORDER = ['job-tracker', 'redis', 'qa-suite', 'pipeline', 'dashboard', 'retail', 'ab-test', 'ad-lab', 'securechat']
# the card each role page opens with (its strongest project); the rest follow ORDER
LEAD = {'data-engineer': 'pipeline', 'qa': 'qa-suite', 'data-analyst': 'retail', 'it-support': 'ad-lab'}


def load_cards():
    cards = {}
    for f in sorted((ROOT / 'cards').glob('*.html')):
        first, body = f.read_text(encoding='utf-8').split('\n', 1)
        m = re.fullmatch(r'<!-- roles: (.*) -->', first.strip())
        assert m, f'{f.name}: first line must be <!-- roles: ... -->'
        roles = set(m.group(1).split())
        unknown = roles - set(ROLES) - {'home'}
        assert not unknown, f'{f.name}: unknown roles {unknown}'
        assert f.stem in ORDER, f'{f.name}: add it to ORDER'
        cards[f.stem] = (roles, body)
    return cards


def entries(cards, role, indent='      '):
    ids = sorted((i for i in cards if role in cards[i][0]), key=lambda i: (i != LEAD.get(role), ORDER.index(i)))
    body = '\n'.join(indent + '  ' + l for c in ids for l in cards[c][1].rstrip('\n').split('\n'))
    return f'{indent}<div class="entries">\n{body}\n{indent}</div>', len(ids)


def resume_menu(current=None):
    cur = lambda s: ' aria-current="page"' if s == current else ''
    items = ''.join(f'<li{" class=\"menu-sep\"" if n == 0 else ""}><a href="{s}.html"{cur(s)}>{v[0]}</a></li>'
                    for n, (s, v) in enumerate(ROLES.items()))
    return ('<details class="menu"><summary>Resumes</summary><ul>'
            f'<li><a href="Pukar_Puri_Resume.pdf">General resume (PDF)</a></li>{items}</ul></details>')


def between(text, start, end, new):
    a, b = text.index(start) + len(start), text.index(end)
    return text[:a] + new + text[b:]


def build():
    cards = load_cards()
    index_path = ROOT / 'index.html'
    index = index_path.read_text(encoding='utf-8')
    home, _ = entries(cards, 'home')
    index = between(index, '<!-- roles-nav -->', '<!-- /roles-nav -->', resume_menu())
    index = between(index, '<!-- cards:home -->\n', '<!-- /cards -->', home + '\n')
    index_path.write_text(index, encoding='utf-8')

    head, rest = index.split('<main id="main">', 1)
    tail = rest.split('</main>', 1)[1]
    for slug, (label, h1, lead, pdf) in ROLES.items():
        assert (ROOT / pdf).exists(), pdf
        g, count = entries(cards, slug)
        g = re.sub(r'<(/?)h3>', r'<\1h2>', g)  # no h2 on a role page, so entry titles step down from the h1
        assert count, f'no cards for {slug}'
        name = label if label[:2].isupper() else label.lower()
        title = f'Pukar Puri: {name} portfolio'
        others = ''.join(f'<a href="{s}.html">{v[0]}</a>' for s, v in ROLES.items() if s != slug)
        main = f'''<main id="main">
  <section aria-labelledby="role-h">
    <div class="wrap">
      <div class="role-head">
        <p class="crumb"><a href="index.html">Pukar Puri</a> / {label}</p>
        <h1 id="role-h">{h1}</h1>
        <p class="lead">{lead}</p>
        <div class="actions"><a class="button" href="{pdf}">Download my {name} resume</a><a href="mailto:pukarpuri@gmail.com">pukarpuri@gmail.com</a></div>
      </div>
{g}
      <p class="role-others">Other roles: {others}</p>
    </div>
  </section>
</main>'''
        page = between(head, '<!-- roles-nav -->', '<!-- /roles-nav -->', resume_menu(slug)) + main + tail
        page = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page)
        page = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*', rf'\g<1>{lead}', page)
        page = re.sub(r'(<meta property="og:title" content=")[^"]*', rf'\g<1>{title}', page)
        page = page.replace('<link rel="canonical" href="https://pukarpuri17.github.io/">',
                            f'<link rel="canonical" href="https://pukarpuri17.github.io/{slug}.html">')
        assert f'{slug}.html">' in page and 'href="#' not in page.replace('href="#main"', '')
        (ROOT / f'{slug}.html').write_text(page, encoding='utf-8')
        print(f'{slug}.html: {count} projects')


if __name__ == '__main__':
    build()
