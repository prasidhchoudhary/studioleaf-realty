"""One-time import of the Chandor client pages from the old Netlify site."""
import re, urllib.request, pathlib
SRC = 'https://studioleaf-goa-plots.netlify.app'
DEST = pathlib.Path('chandor-shortlist')
def get(path):
    req = urllib.request.Request(SRC + path, headers={'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache'})
    return urllib.request.urlopen(req, timeout=60).read().decode('utf-8')
def clean(t):
    t = re.sub(r'<!-- This site is hosted on Netlify[\s\S]*?-->\n?', '', t)
    t = re.sub(r'<script async src="/\.netlify/scripts/hud[^>]*></script>\n?', '', t)
    t = t.replace('https://studioleaf-goa-plots.netlify.app/archive', 'https://realty.studioleaf.co.in/chandor-shortlist/archive/')
    t = t.replace('https://studioleaf-goa-plots.netlify.app', 'https://realty.studioleaf.co.in/chandor-shortlist')
    return t
main = clean(get('/'))
arch = clean(get('/archive/'))
assert 'goo.gl' not in main + arch, 'map links found'
main = main.replace('href="/archive"', 'href="/chandor-shortlist/archive/"').replace('href="/archive/"', 'href="/chandor-shortlist/archive/"')
arch = arch.replace('href="/"', 'href="/chandor-shortlist/"')
(DEST / 'archive').mkdir(parents=True, exist_ok=True)
(DEST / 'index.html').write_text(main, encoding='utf-8')
(DEST / 'archive' / 'index.html').write_text(arch, encoding='utf-8')
print('imported', len(main), len(arch))
