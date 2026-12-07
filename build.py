"""Build the Studio LEAF Realty site from data/plots.csv.

Outputs (all generated, do not edit by hand):
  index.html              home page with every plot
  p/<id>/index.html       one page per plot
  p/<id>/og.png           WhatsApp / social preview image per plot

Run:  python3 build.py
"""
import csv, html, json, math, pathlib, re

ROOT = pathlib.Path(__file__).parent
SITE = 'https://realty.studioleaf.co.in'
SQ = 10.7639
STRIP = {'north coast': 'n', 'beach villages': 'b', 'inland': 'i'}
STRIP_NAME = {'n': 'The northern coast', 'b': 'The beach villages', 'i': 'The inland villages'}
WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten',
         'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen',
         'nineteen', 'twenty']
ZL = {'ok': 'Clear', 'lik': 'Likely clear', 'chk': 'To check', 'na': 'n/a'}


def word(n):
    return WORDS[n] if n < len(WORDS) else str(n)


def inr(n):
    """Indian digit grouping, e.g. 1234567 -> 12,34,567."""
    n = int(round(n))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r'(\d)(?=(\d\d)+$)', r'\1,', head)
        s = head + ',' + tail
    return ('-' if n < 0 else '') + s


def crore(n):
    if n < 1e7:
        v = round(n / 1e5, 2)
        return f'₹{v:g} L'
    return f'₹{n / 1e7:.2f} Cr'


def pts(s):
    s = (s or '').strip()
    if not s:
        return None
    return [[float(a) for a in p.split(',')] for p in s.split()]


# ---------------------------------------------------------------- sketch geometry

def sketch_geometry(area, shape, keep):
    P = [q[:] for q in shape]
    xs = [q[0] for q in P]; ys = [q[1] for q in P]
    if not keep and (max(ys) - min(ys)) > 1.5 * (max(xs) - min(xs)):
        P = [[y, -x] for x, y in P]
    mnx = min(q[0] for q in P); mny = min(q[1] for q in P)
    P = [[x - mnx, y - mny] for x, y in P]
    PW = max(q[0] for q in P); PH = max(q[1] for q in P)
    sb = 2 if area < 600 else 3
    n = len(P)
    A = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    s = 1 if A > 0 else -1
    L = []
    for i in range(n):
        q, r = P[i], P[(i + 1) % n]
        dx, dy = r[0] - q[0], r[1] - q[1]
        l = math.hypot(dx, dy)
        nx, ny = -dy / l * s, dx / l * s
        L.append([q[0] + nx * sb, q[1] + ny * sb, dx, dy])
    ins = []
    for i in range(n):
        e, g = L[i], L[(i + n - 1) % n]
        den = g[2] * e[3] - g[3] * e[2]
        if abs(den) < 1e-9:
            ins.append([e[0], e[1]]); continue
        t = ((e[0] - g[0]) * e[3] - (e[1] - g[1]) * e[2]) / den
        ins.append([g[0] + g[2] * t, g[1] + g[3] * t])

    def span(poly, y):
        X = []
        m = len(poly)
        for i in range(m):
            a, b = poly[i]; c, d = poly[(i + 1) % m]
            if (b <= y < d) or (d <= y < b):
                X.append(a + (y - b) * (c - a) / (d - b))
        X.sort()
        return [X[0], X[-1]] if len(X) >= 2 else None

    def band(y0, h):
        l, r = -1e9, 1e9
        for k in range(9):
            sp = span(ins, y0 + h * k / 8)
            if not sp:
                return None
            l = max(l, sp[0]); r = min(r, sp[1])
        return [l, r] if r > l else None

    iy = [q[1] for q in ins]
    y0 = min(iy) + 0.01
    IH = max(iy) - y0
    target = min(area * 0.32, 300)
    house, best = None, 0
    ys = y0
    done = False
    while ys <= y0 + IH * 0.5 and not done:
        h = 4.0
        while h <= IH * 0.7:
            b = band(ys, h)
            if b:
                bw = b[1] - b[0]; wide = bw > 30
                w = min(bw - (14 if wide else 0), h * 3.2)
                if w >= 4:
                    cx = (b[0] + b[1]) / 2
                    r = [b[0] if wide else cx - w / 2, ys, w, h]
                    if w * h >= target:
                        house = r; done = True; break
                    if w * h > best:
                        best = w * h; house = r
            h += 0.5
        ys += 0.5
    pool, side = None, 0
    if house:
        pw = 10 if house[2] >= 16 else 7
        ph = 4 if pw > 7 else 3
        py = house[1] + house[3] + 2
        b = band(py, ph)
        if b and b[1] - b[0] >= pw + 1 and py + ph <= y0 + IH - 1:
            cx = (b[0] + b[1]) / 2
            pool = [cx - pw / 2, py, pw, ph]
        else:
            by = house[1] + max(0, (house[3] - ph) / 2)
            bb = band(by, ph)
            if bb:
                if bb[1] - (house[0] + house[2]) >= pw + 3:
                    pool = [house[0] + house[2] + 2, by, pw, ph]; side = 1
                elif house[0] - bb[0] >= pw + 3:
                    pool = [house[0] - 2 - pw, by, pw, ph]; side = -1
    gy = (pool[1] + pool[3]) if (pool and not side) else ((house[1] + house[3]) if house else y0)
    gl = y0 + IH - gy
    gpos = None
    if gl >= 7:
        sp = band(gy + gl * 0.35, gl * 0.3)
        gpos = [((sp[0] + sp[1]) / 2) if sp else PW / 2, gy + gl / 2]
    elif house:
        by = house[1] + house[3] / 2
        sp = span(ins, by)
        if sp:
            rx = pool[0] + pool[2] if (pool and side == 1) else house[0] + house[2]
            lx = pool[0] if (pool and side == -1) else house[0]
            rg, lg = sp[1] - rx, lx - sp[0]
            if max(rg, lg) >= 12:
                gpos = [rx + rg / 2, by] if rg >= lg else [sp[0] + lg / 2, by]
    return dict(P=P, ins=ins, PW=PW, PH=PH, sb=sb, house=house, pool=pool, gpos=gpos,
                fp=(house[2] * house[3]) if house else 0)


def sketch_svg(p, g):
    W, H, pad = 360, 230, 26
    k = min((W - 2 * pad) / g['PW'], (H - pad - 46) / g['PH'])
    ox = (W - g['PW'] * k) / 2
    base = pad + g['PH'] * k
    X = lambda x: f'{ox + x * k:.1f}'
    Y = lambda y: f'{base - y * k:.1f}'
    poly = lambda q: ' '.join(f'{X(x)},{Y(y)}' for x, y in q)

    def rect(r, fill, sw):
        return (f'<rect x="{X(r[0])}" y="{Y(r[1] + r[3])}" width="{r[2] * k:.1f}" height="{r[3] * k:.1f}" '
                f'fill="{fill}" stroke="#1A1A18" stroke-width="{sw}"/>')
    dash = '' if p['drawn'] else ' stroke-dasharray="6 4"'
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Feasibility sketch for {html.escape(p["name"])}: '
         f'plot outline, setback line, house footprint{", pool" if g["pool"] else ""} and garden">',
         f'<polygon points="{poly(g["P"])}" fill="#E4E9DE" stroke="#1A1A18" stroke-width="1.4"{dash}/>',
         f'<polygon points="{poly(g["ins"])}" fill="none" stroke="#5A5A5A" stroke-width=".8" stroke-dasharray="3 3"/>']
    h = g['house']
    if h:
        o.append(rect(h, '#8FA882', 1))
        o.append(f'<text x="{X(h[0] + h[2] / 2)}" y="{float(Y(h[1] + h[3] / 2)) + 4:.1f}" text-anchor="middle" font-size="11">house</text>')
    pl = g['pool']
    if pl:
        o.append(rect(pl, '#9fc0c9', .7))
        if pl[3] * k >= 11:
            o.append(f'<text x="{X(pl[0] + pl[2] / 2)}" y="{float(Y(pl[1] + pl[3] / 2)) + 3.5:.1f}" text-anchor="middle" font-size="9">pool</text>')
    if g['gpos']:
        gx, gy = g['gpos']
        o.append(f'<text x="{X(gx)}" y="{float(Y(gy)) + 4:.1f}" text-anchor="middle" font-size="11" fill="#5F7754">garden</text>')
    o.append(f'<path d="M{ox - 6:.1f} {base + 11:.1f}H{ox + g["PW"] * k + 6:.1f}" stroke="#5A5A5A" stroke-width="3" opacity=".45"/>')
    o.append(f'<text x="{W / 2}" y="{base + 26:.1f}" text-anchor="middle" font-size="10.5" fill="#5A5A5A">{html.escape(p["road"] or "Road side")}</text>')
    ten = 10 * k
    o.append(f'<g transform="translate({W - pad - ten:.1f} {H - 8})"><path d="M0 0H{ten:.1f}" stroke="#1A1A18" stroke-width="1.5"/>'
             f'<text x="{ten / 2:.1f}" y="-5" text-anchor="middle" font-size="9.5" fill="#5A5A5A">10 m</text></g>')
    o.append(f'<text x="{pad - 14}" y="{H - 6}" font-size="9.5" fill="#5A5A5A">'
             f'{"Outline from survey dimensions" if p["drawn"] else "Shape indicative: area to scale"}</text></svg>')
    return ''.join(o)


# ---------------------------------------------------------------- data

def load():
    rows = list(csv.DictReader(open(ROOT / 'data' / 'plots.csv', encoding='utf-8')))
    PL = []
    for r in rows:
        if (r.get('show') or 'yes').strip().lower() in ('no', 'n', 'hide', 'false', '0'):
            continue
        strip = STRIP.get((r['area_type'] or '').strip().lower(), 'b')
        area = float(r['area_m2']); rate = float(r['rate_per_m2'])
        shape = pts(r['shape_m']) or [[0, 0], [math.sqrt(area), 0], [math.sqrt(area), math.sqrt(area)], [0, math.sqrt(area)]]
        p = dict(id=r['id'].strip(), short=r['short_name'].strip() or r['name'].strip(), name=r['name'].strip(),
                 strip=strip, set='Inland' if strip == 'i' else 'Coast', area=area, rate=rate,
                 drive=r['drive'].strip(), beach=r['beach'].strip(), zone=r['zone'].strip(), appr=r['approvals'].strip(),
                 link='', mx=float(r['map_x'] or 300), my=float(r['map_y'] or 360), pts=shape,
                 drawn=(r['shape_from_survey'] or '').strip().lower() == 'yes',
                 note=r['note'].strip(), check=r['being_confirmed'].strip(), v=r['verdict'].strip(),
                 road=r['road_label'].strip())
        if r.get('status_tag', '').strip():
            p['status'] = r['status_tag'].strip()
        if r.get('label_x', '').strip():
            p['lx'] = float(r['label_x']); p['ly'] = float(r['label_y'])
        st = []
        for part in (r['checks'] or '').split('|'):
            part = part.strip()
            if not part or '=' not in part:
                continue
            label, rest = part.split('=', 1)
            code, _, text = rest.partition(':')
            code = code.strip() if code.strip() in ZL else 'chk'
            st.append([label.strip(), code, text.strip()])
        p['st'] = st
        g = sketch_geometry(area, pts(r['sketch_shape_m']) or shape, (r['sketch_keep_orientation'] or '').strip().lower() == 'yes')
        p['sk'] = sketch_svg(p, g); p['fp'] = round(g['fp']); p['sb'] = g['sb']
        p['_geo'] = g
        p['cost'] = area * rate
        PL.append(p)
    for i, p in enumerate(sorted(PL, key=lambda q: q['cost'])):
        p['n'] = i + 1
    return PL


# ---------------------------------------------------------------- pages

def fit(p):
    s1, s2 = p['area'] * .8 * SQ, p['area'] * .6 * SQ
    if s2 >= 5000:
        return 'Fits 5–6 bedrooms'
    if s1 >= 5000:
        return '5–6 bedrooms only if S1'
    return 'Best for 3–4 bedrooms'


PAGES = {
    'home': {
        'path': 'index.html',
        'sections': ['symbols', 'leafhero', 'top', 'lay', 'about', 'plots', 'contact'],
        'nav': [('#lay', 'The south'), ('#plots', 'Plots'), ('#architect', 'The architect'), ('/buying/', 'Buying in Goa'), ('#contact', 'Contact'), ('https://www.studioleaf.co.in', 'Architecture ↗')],
        'title': 'South Goa Plots',
        'url': '/',
    },
    'buying': {
        'path': 'buying/index.html',
        'sections': ['bhead', 'value', 'prices', 'compare', 'visit', 'before', 'contact'],
        'nav': [('/#plots', 'All plots'), ('/#lay', 'The south'), ('#prices', 'Prices'), ('#before', 'Before you buy'), ('#contact', 'Contact'), ('https://www.studioleaf.co.in', 'Architecture ↗')],
        'title': 'Buying land in South Goa | Studio LEAF Realty',
        'url': '/buying/',
    },
}


def build_index(PL):
    t = (ROOT / 'src' / 'index.template.html').read_text(encoding='utf-8')
    js = [{k: v for k, v in p.items() if not k.startswith('_') and k not in ('cost', 'n', 'sk')} for p in PL]
    n = len(PL)
    sanad = sum(1 for p in PL if any(a.lower() == 'sanad' and c in ('ok',) for a, c, _ in p['st']))
    base = (t.replace('/*@@PL@@*/[]', json.dumps(js, ensure_ascii=False).replace('</', '<\\/'))
             .replace('@@NW@@', word(n)).replace('@@NWC@@', word(n).capitalize())
             .replace('@@SANAD@@', word(sanad).capitalize())
             .replace('@@LEAFART@@', (ROOT / 'src' / 'leafart.svg.html').read_text(encoding='utf-8')))
    for key, pg in PAGES.items():
        keep = set(pg['sections'])
        out = re.sub(r'<!--S:(\w+)-->([\s\S]*?)<!--/S-->',
                     lambda m: m.group(2) if m.group(1) in keep else '', base)
        nav = '<nav aria-label="Sections">' + ''.join(f'<a href="{h}"' + (' target="_blank" rel="noopener"' if h.startswith('http') else '') + f'>{html.escape(l)}</a>' for h, l in pg['nav']) + '</nav>'
        out = out.replace('@@NAV@@', nav)
        out = out.replace('<title>South Goa Plots</title>', f'<title>{html.escape(pg["title"])}</title>')
        out = out.replace('<meta property="og:url" content="https://realty.studioleaf.co.in/">',
                          f'<meta property="og:url" content="https://realty.studioleaf.co.in{pg["url"]}">')
        dest = ROOT / pg['path']
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(out, encoding='utf-8')


def build_plot_pages(PL):
    t = (ROOT / 'src' / 'plot.template.html').read_text(encoding='utf-8')
    style = re.search(r'<style>([\s\S]*?)</style>', (ROOT / 'src' / 'index.template.html').read_text(encoding='utf-8')).group(1)
    logo = re.search(r'<svg class="lg"[\s\S]*?</svg>', (ROOT / 'src' / 'index.template.html').read_text(encoding='utf-8')).group(0)
    e = html.escape
    for p in PL:
        url = f'{SITE}/p/{p["id"]}/'
        title = f'Plot {p["n"]} · {p["name"]}, {inr(p["area"])} m² · {crore(p["cost"])}'
        checks = ''.join(f'<li><span>{e(a)}</span><span class="z {c}">{ZL[c]}</span><span class="d">{e(d)}</span></li>' for a, c, d in p['st'])
        others = ''.join(f'<li><a href="/p/{q["id"]}/">Plot {q["n"]}. {e(q["name"])}</a> <span class="soft">{inr(q["area"])} m², {crore(q["cost"])}</span></li>'
                         for q in sorted(PL, key=lambda q: q['n']) if q['id'] != p['id'])
        wa = ('https://wa.me/919209008327?text=' +
              re.sub(r'[^A-Za-z0-9\-_.~]', lambda m: ''.join(f'%{b:02X}' for b in m.group(0).encode()),
                     f'Hi Prasidh, I\'m interested in plot {p["n"]}: {inr(p["area"])} m² in {p["name"]} ({crore(p["cost"])}). {url}'))
        vals = {
            'STYLE': style, 'LOGO': logo, 'TITLE': e(title), 'DESC': e(p['v'] or p['note']), 'URL': url,
            'OG': f'{url}og.png', 'N': str(p['n']), 'NAME': e(p['name']), 'WHERE': e(f'{STRIP_NAME[p["strip"]]}. {p["drive"]}'),
            'TAG': e(p.get('status') or fit(p)), 'PRICE': crore(p['cost']), 'AREA': inr(p['area']),
            'SQFT': inr(p['area'] * SQ), 'RATE': inr(p['rate']), 'BEACH': e(p['beach']), 'ZONE': e(p['zone']),
            'APPR': e(p['appr']), 'S2': inr(p['area'] * .6 * SQ), 'S1': inr(p['area'] * .8 * SQ), 'FIT': fit(p),
            'NOTE': e(p['note']), 'CHECK': e(p['check']), 'VERDICT': e(p['v']), 'SKETCH': p['sk'],
            'FP': inr(p['fp']), 'TWO': inr(p['fp'] * 2 * SQ), 'SB': str(p['sb']), 'CHECKS': checks,
            'OTHERS': others, 'WA': wa, 'PLOTLABEL': e(f'Plot {p["n"]}: {p["name"]}, {inr(p["area"])} m², {crore(p["cost"])}'),
            'ID': p['id'],
            'PLOTJSON': json.dumps(f'Plot {p["n"]}, {p["name"]}, {inr(p["area"])} m², {crore(p["cost"])} ({url})', ensure_ascii=False).replace('</', '<\\/'),
        }
        out = t
        for k, v in vals.items():
            out = out.replace('@@' + k + '@@', v)
        d = ROOT / 'p' / p['id']
        d.mkdir(parents=True, exist_ok=True)
        (d / 'index.html').write_text(out, encoding='utf-8')
        og_image(p, d / 'og.png')


# ---------------------------------------------------------------- preview image

def og_image(p, path):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 630
    im = Image.new('RGB', (W, H), '#DDD8CC')
    d = ImageDraw.Draw(im)
    fdir = ROOT / 'assets' / 'fonts'

    def font(name, size, weight):
        f = ImageFont.truetype(str(fdir / name), size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        return f
    serif = lambda s, w=400: font('CormorantGaramondvar.ttf', s, w)
    sans = lambda s, w=300: font('Jostvar.ttf', s, w)
    try:
        logo = Image.open(ROOT / 'assets' / 'logo.png').convert('RGBA')
        lw = 300; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
        im.paste(logo, (64, 56), logo)
    except FileNotFoundError:
        d.text((64, 56), 'STUDIO LEAF', font=sans(40, 400), fill='#1A1A18')
    d.text((64, 150), f'PLOT {p["n"]} · SOUTH GOA', font=sans(26, 500), fill='#5F7754')
    # title, wrapped to the left column
    def wrap(text, f, width):
        words, lines, cur = text.split(), [], ''
        for w in words:
            t = (cur + ' ' + w).strip()
            if d.textlength(t, font=f) <= width:
                cur = t
            else:
                lines.append(cur); cur = w
        if cur:
            lines.append(cur)
        return lines
    y = 190
    for line in wrap(p['name'], serif(68, 500), 560)[:2]:
        d.text((64, y), line, font=serif(68, 500), fill='#1A1A18'); y += 74
    y += 10
    d.text((64, y), crore(p['cost']), font=serif(84, 500), fill='#1A1A18'); y += 100
    d.text((64, y), f'{inr(p["area"])} m²  ·  ₹{inr(p["rate"])} per m²', font=serif(40, 500), fill='#3a3a36'); y += 56
    for line in wrap(fit(p) + ' · ' + p['zone'], sans(26, 300), 560)[:2]:
        d.text((64, y), line, font=sans(26, 300), fill='#5A5A5A'); y += 34
    d.text((64, H - 70), 'realty.studioleaf.co.in', font=sans(28, 400), fill='#5F7754')
    # sketch panel
    bx, by, bw, bh = 680, 70, 460, 490
    d.rectangle([bx, by, bx + bw, by + bh], fill='#F2EEE5', outline='#BEB8AA', width=2)
    g = p['_geo']
    pad = 40
    k = min((bw - 2 * pad) / g['PW'], (bh - 2 * pad - 60) / g['PH'])
    ox = bx + (bw - g['PW'] * k) / 2
    base = by + (bh - (g['PH'] * k + 60)) / 2 + g['PH'] * k
    T = lambda q: (ox + q[0] * k, base - q[1] * k)
    d.polygon([T(q) for q in g['P']], fill='#E4E9DE', outline='#1A1A18', width=3)

    def dashed(poly, col, wdt, seg=8):
        m = len(poly)
        for i in range(m):
            (x1, y1), (x2, y2) = T(poly[i]), T(poly[(i + 1) % m])
            L = math.hypot(x2 - x1, y2 - y1); nseg = max(1, int(L // seg))
            for j in range(0, nseg, 2):
                a, b = j / nseg, min(1, (j + 1) / nseg)
                d.line([(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a), (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b)], fill=col, width=wdt)
    dashed(g['ins'], '#5A5A5A', 2)
    if not p['drawn']:
        dashed(g['P'], '#F2EEE5', 4, 16)  # break the outline to read as indicative
    def R(r, fill, label, fs):
        x0, y1 = T([r[0], r[1]]); x1, y0 = T([r[0] + r[2], r[1] + r[3]])
        d.rectangle([x0, y0, x1, y1], fill=fill, outline='#1A1A18', width=2)
        if label and (y1 - y0) > fs + 6 and (x1 - x0) > fs * 3:
            f = sans(fs, 400); tw = d.textlength(label, font=f)
            d.text(((x0 + x1 - tw) / 2, (y0 + y1) / 2 - fs * .62), label, font=f, fill='#1A1A18')
    if g['house']:
        R(g['house'], '#8FA882', 'house', 22)
    if g['pool']:
        R(g['pool'], '#9fc0c9', 'pool', 16)
    if g['gpos']:
        f = sans(22, 400); gx, gy = T(g['gpos']); tw = d.textlength('garden', font=f)
        d.text((gx - tw / 2, gy - 14), 'garden', font=f, fill='#5F7754')
    d.line([(ox - 10, base + 16), (ox + g['PW'] * k + 10, base + 16)], fill='#a9a497', width=6)
    f = sans(20, 300); lab = p['road'] or 'Road side'; tw = d.textlength(lab, font=f)
    d.text((bx + (bw - tw) / 2, base + 26), lab, font=f, fill='#5A5A5A')
    d.text((bx + 18, by + bh - 36), 'Feasibility sketch, indicative', font=sans(18, 300), fill='#5A5A5A')
    im.save(path, optimize=True)


def main():
    PL = load()
    build_index(PL)
    build_plot_pages(PL)
    print(f'built {len(PL)} plots')


if __name__ == '__main__':
    main()
