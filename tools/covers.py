"""Draw the pictures for projects that have no screen of their own, from figures in their READMEs.

    python tools/covers.py      needs Playwright; writes img/<slug>.webp at 1600x1000

Sources: redis-clone-java README (benchmark), h1b-sponsor-pipeline README (architecture),
job-tracker-qa and qa-automation-java BUGS.md, securechatsystem README,
backup-recovery-lab README (results).
"""
import io
import pathlib

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
BENCH = [('SET', 74766, 70348), ('GET', 76864, 72860), ('INCR', 66423, 73073),
         ('LPUSH', 73099, 73126), ('RPOP', 78647, 74047), ('HSET', 78034, 74239)]
BUGS = [('High', 'Signing in again after signing out fails with "Request failed (403)"'),
        ('Medium', 'API stores company and role with surrounding spaces'),
        ('Low', 'Typing in the add form while a save is in progress gets erased')]
DEFECTS = [('High', 'Missing required field returns 500, not 400'), ('High', 'Checkout before check-in is accepted'),
           ('Medium', 'Negative total price is accepted'), ('High', 'Non-numeric price is stored as null'),
           ('High', 'Impossible dates are silently changed'), ('Low', 'Empty first name is accepted'),
           ('Medium', 'Two of three images fail to load')]
FLOW = [('Excel', 'Labor Department workbook, 119,207 filings'), ('Parquet', 'typed, compressed'),
        ('DuckDB', 'new and changed files only'), ('dbt', 'models and data tests'), ('103,500', 'certified H-1B cases')]


DRILL = [('8.3 s', 'Deleted folder'), ('13.0 s', 'Ransomware on the file share'), ('3.8 s', 'Database table dropped'),
         ('91.8 s', 'Everything lost except the offsite copy')]


def bars():
    rows = ''.join(f'<p>{c}</p><div><i class="r" style="width:{r / 800}%">{r:,}</i><i class="m" style="width:{m / 800}%">{m:,}</i></div>'
                   for c, r, m in BENCH)
    return f'<h1>Requests per second</h1><p class="key"><b class="m"></b>This server <b class="r"></b>Redis 7.4</p><div class="bars">{rows}</div>'


def tickets(title, items, small=''):
    return f'<h1>{title}</h1><ul class="{small}">' + ''.join(f'<li><b class="{s}">{s}</b>{x}</li>' for s, x in items) + '</ul>'


def steps(title, items):
    return f'<h1>{title}</h1><ol>' + ''.join(f'<li><b>{n}</b><span>{x}</span></li>' for n, x in items) + '</ol>'


def chat():
    return ('<h1>Messages encrypted in transit</h1><div class="chat"><p>Client<em>types a message</em></p>'
            '<div><span>RSA-2048 key exchange</span><code>gAAAAAB…</code><span>Fernet-encrypted messages</span></div>'
            '<p>Server<em>checks the sign-in</em></p></div>')


COVERS = {'redis': ('#14321f', bars()), 'pipeline': ('#17326f', steps('Raw filings to ranked sponsors', FLOW)),
          'qa-suite': ('#8f3520', tickets('Three bugs in my own app', BUGS)),
          'qa-java': ('#8f3520', tickets('Seven defects in apps I didn\'t write', DEFECTS, 'small')),
          'backup': ('#8f3520', steps('Broken on purpose, then recovered', DRILL)),
          'securechat': ('#2b2440', chat())}
CSS = '''@font-face{font-family:D;src:url(/fonts/BigShouldersDisplay-normal.woff2);font-weight:500 900}
@font-face{font-family:T;src:url(/fonts/InstrumentSans-normal.woff2);font-weight:400 700}
*{margin:0;padding:0;box-sizing:border-box}
body{width:800px;height:500px;padding:36px 44px;color:#ede8dc;font:500 20px/1.3 T;display:flex;flex-direction:column;justify-content:space-between}
h1{font:800 50px/1 D} ul,ol{list-style:none} b{font-weight:600}
.key{display:flex;gap:10px;align-items:center}.key b{width:18px;height:18px}.key .r{margin-left:16px}
.m{background:#b8e04a;color:#14321f}.r{background:#ffffff33}
.bars{display:grid;grid-template-columns:76px 1fr;gap:9px;align-items:center}.bars i{display:block;font:600 16px/23px T;padding:0 8px;text-align:right}
ul{display:grid;gap:14px}li{display:flex;gap:20px;align-items:center}
ul li{background:#fff;color:#17191b;padding:20px;font-size:23px}ul.small{gap:7px}ul.small li{padding:8px 16px;font-size:20px}
ul b{flex:none;width:92px;text-align:center;font-size:17px;padding:4px 0;color:#fff}.High{background:#b3261e}.Medium{background:#8a5a00}.Low{background:#4a5a66}
ol{display:grid;gap:9px}ol li{background:#ffffff1c;padding:13px 20px}ol b{font:800 32px/1 D;width:150px}ol li:last-child{background:#ffd34d;color:#17326f}
.chat{display:grid;grid-template-columns:180px 1fr 180px;align-items:center;flex:1;gap:22px}.chat p{background:#fff;color:#2b2440;font:800 38px/1 D;padding:46px 14px;text-align:center}
.chat em{display:block;font:500 17px/1.3 T;margin-top:10px}.chat div{display:grid;gap:16px;text-align:center}.chat code{font:600 34px Consolas;color:#9db4ff;border-block:3px solid #9db4ff;padding:14px 0}'''

if __name__ == '__main__':
    with sync_playwright() as p:
        page = p.chromium.launch().new_page(viewport={'width': 800, 'height': 500}, device_scale_factor=2)
        page.route('http://covers.test/**', lambda r: r.fulfill(path=ROOT / r.request.url.split('covers.test/')[1])
                   if '/fonts/' in r.request.url else r.fulfill(body='', content_type='text/html'))
        for slug, (ground, body) in COVERS.items():
            page.goto('http://covers.test/')
            page.set_content(f'<meta charset="utf-8"><style>{CSS}body{{background:{ground}}}</style>{body}')
            page.evaluate('document.fonts.ready')
            assert page.evaluate('document.body.scrollHeight') <= 500, f'{slug} does not fit'
            Image.open(io.BytesIO(page.screenshot())).convert('RGB').save(ROOT / 'img' / f'{slug}.webp', quality=86, method=6)
            print(slug)
