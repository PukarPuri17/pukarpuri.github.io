"""Builds the home page's project grid and one page per role from cards/*.html.

Add a project: write cards/<id>.html whose first line is `<!-- roles: home data-analyst ... -->`,
then run `python build_roles.py`. Role slugs are the keys of ROLES; `home` puts it on index.html.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
EMAIL = 'mailto:pukarpuri@gmail.com'

# slug: (label, h1, lead, resume pdf). Card order on each page = order in ORDER.
ROLES = {
    'software': ('Software engineer', 'Software engineering projects',
                 'Full-stack Java and React apps, shipped and tested. My live job tracker passes 73 outside tests.',
                 'resumes/Pukar_Puri_Resume_Software_Engineer.pdf'),
    'data-analyst': ('Data analyst', 'Data analysis projects',
                     'SQL, Power BI, Excel and Tableau on real data, written up as findings a manager can act on.',
                     'resumes/Pukar_Puri_Resume_Data_Analyst.pdf'),
    'data-engineer': ('Data engineer', 'Data engineering projects',
                      'Tested pipelines from raw files to a warehouse: 119,207 Department of Labor filings cleaned with SQL in DuckDB.',
                      'resumes/Pukar_Puri_Resume_Data_Engineer.pdf'),
    'qa': ('QA engineer', 'QA and test automation projects',
           'Black-box test automation: 73 API, security and Playwright tests that caught 3 real bugs.',
           'resumes/Pukar_Puri_Resume_QA_Test_Automation.pdf'),
    'it-support': ('IT support', 'IT support projects',
                   'A Windows Server domain built from scratch, with scripted helpdesk runbooks that pass 15 of 15 checks.',
                   'resumes/Pukar_Puri_Resume_IT_Support.pdf'),
}
ORDER = ['retail', 'ab-test', 'job-tracker', 'qa-suite', 'pipeline', 'dashboard', 'ad-lab', 'securechat']
# the card each role page opens with (its strongest project); the rest follow ORDER
LEAD = {'software': 'job-tracker', 'data-engineer': 'pipeline', 'qa': 'qa-suite', 'it-support': 'ad-lab'}


def load_cards():
    cards = {}
    for f in sorted((ROOT / 'cards').glob('*.html')):
        first, body = f.read_text(encoding='utf-8').split('\n', 1)
        m = re.fullmatch(r'<!-- roles: (.*) -->', first.strip())
        assert m, f'{f.name}: first line must be <!-- roles: ... -->'
        roles = set(m.group(1).split())
        unknown = roles - set(ROLES) - {'home'}
        assert not unknown, f'{f.name}: unknown roles {unknown}'
        cards[f.stem] = (roles, body)
    return cards


def grid(cards, role, indent='        '):
    ids = sorted((i for i in cards if role in cards[i][0]),
                 key=lambda i: (i != LEAD.get(role), ORDER.index(i) if i in ORDER else len(ORDER)))
    out = []
    for n, i in enumerate(ids):
        span = 'span-12' if n == len(ids) - 1 and len(ids) % 2 else 'span-6'  # odd count: last card full width
        body = cards[i][1].replace('class="card card--row card--open"', f'class="card card--row card--open {span}"', 1)
        out.append('\n'.join(indent + '  ' + l if l else l for l in body.rstrip('\n').split('\n')))
    return f'{indent}<div class="grid">\n' + '\n'.join(out) + f'\n{indent}</div>', len(ids)


def role_links(current=None):
    links = ''.join(f'<a href="{s}.html"{" aria-current=\"page\"" if s == current else ""}>{v[0]}</a>'
                    for s, v in ROLES.items())
    return f'<nav class="role-links" aria-label="Projects by role"><span class="muted">By role:</span>{links}</nav>'


def between(text, start, end, new):
    a, b = text.index(start) + len(start), text.index(end)
    return text[:a] + new + text[b:]


def build():
    cards = load_cards()
    index_path = ROOT / 'index.html'
    index = index_path.read_text(encoding='utf-8')
    home_grid, _ = grid(cards, 'home')
    index = between(index, '<!-- roles-nav -->', '<!-- /roles-nav -->', role_links())
    index = between(index, '<!-- cards:home -->\n', '\n        <!-- /cards -->', home_grid)
    index_path.write_text(index, encoding='utf-8')

    head, rest = index.split('<main id="top">', 1)
    tail = rest.split('</main>', 1)[1]
    for slug, (label, h1, lead, pdf) in ROLES.items():
        assert (ROOT / pdf).exists(), pdf
        g, count = grid(cards, slug)
        assert count, f'no cards for {slug}'
        title = f'Pukar Puri: {label if label[:2].isupper() else label.lower()} portfolio'
        main = f'''<main id="top">
  <section class="section ground-surface role-page" id="projects" aria-labelledby="projects-h" data-enter>
    <div class="wrap">
      <div class="group">
        <div class="section-head">
          <p class="t-label"><a href="index.html">Pukar Puri</a> / {label}</p>
          <h1 id="projects-h">{h1}</h1>
          <p>{lead}</p>
          <div class="role-actions"><a class="btn btn--primary" href="{pdf}">Download my {label if label[:2].isupper() else label.lower()} resume</a><a class="btn btn--secondary" href="{EMAIL}">Email Pukar</a></div>
          {role_links(slug)}
        </div>
{g}
      </div>
    </div>
  </section>
</main>'''
        page = head + main + tail
        page = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page)
        page = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*', rf'\g<1>{lead}', page)
        page = re.sub(r'(<meta property="og:title" content=")[^"]*', rf'\g<1>{title}', page)
        page = page.replace('href="https://pukarpuri17.github.io/"', f'href="https://pukarpuri17.github.io/{slug}.html"')
        page = page.replace('href="Pukar_Puri_Resume.pdf"', f'href="{pdf}"')
        page = re.sub(r'href="#(?!top")', 'href="index.html#', page)  # nav and footer anchors point home
        assert 'href="#' not in page.replace('href="#top"', '')
        (ROOT / f'{slug}.html').write_text(page, encoding='utf-8')
        print(f'{slug}.html: {count} projects')


if __name__ == '__main__':
    build()
