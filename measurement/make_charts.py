# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Draw the report charts (plain SVG, no dependencies) from summary.json."""
import json, os
here = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(here + '/summary.json'))
COL = {'Stock': '#9aa0a6', 'Upstream': '#4c8df6', 'Upstream V2': '#8ab4f8', 'Upstream V3': '#4c8df6', 'Ours': '#f29900'}
CONDS = ['Good light', 'Noisy', '3 stops under', 'Blurred', 'Small subject']


def chart(title, subtitle, series, fname, ymax=100):
    W, H, L, T, B = 760, 300, 46, 58, 44
    pw, ph = W - L - 16, H - T - B
    names = list(series)
    gw = pw / len(CONDS)
    bw = min(26, (gw - 18) / len(names))
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<text x="{L}" y="20" font-size="15" font-weight="600" fill="#7d8590">{title}</text>',
         f'<text x="{L}" y="38" font-size="11.5" fill="#7d8590">{subtitle}</text>']
    for v in range(0, ymax + 1, 25):
        y = T + ph - ph * v / ymax
        o.append(f'<line x1="{L}" x2="{W-16}" y1="{y:.1f}" y2="{y:.1f}" stroke="#7d8590" stroke-opacity="0.25"/>')
        o.append(f'<text x="{L-6}" y="{y+4:.1f}" font-size="10.5" text-anchor="end" fill="#7d8590">{v}%</text>')
    for ci, c in enumerate(CONDS):
        x0 = L + gw * ci + (gw - bw * len(names)) / 2
        for ni, n in enumerate(names):
            v = series[n][ci]
            h = ph * v / ymax
            x = x0 + bw * ni
            o.append(f'<rect x="{x:.1f}" y="{T+ph-h:.1f}" width="{bw-3:.1f}" height="{h:.1f}" rx="2" fill="{COL[n]}"/>')
            o.append(f'<text x="{x+(bw-3)/2:.1f}" y="{T+ph-h-3:.1f}" font-size="9.5" text-anchor="middle" fill="#7d8590">{v:.0f}</text>')
        o.append(f'<text x="{L+gw*ci+gw/2:.1f}" y="{T+ph+16}" font-size="11.5" text-anchor="middle" fill="#7d8590">{c}</text>')
    x = L
    for n in names:
        o.append(f'<rect x="{x}" y="{H-14}" width="11" height="11" rx="2" fill="{COL[n]}"/><text x="{x+16}" y="{H-4}" font-size="11.5" fill="#7d8590">{n}</text>')
        x += 30 + 7 * len(n)
    o.append('</svg>')
    open(f'{here}/charts/{fname}.svg', 'w').write('\n'.join(o))


for key, c in D['charts'].items():
    chart(c['title'], c['subtitle'], c['series'], key)
print('charts:', ', '.join(D['charts']))
