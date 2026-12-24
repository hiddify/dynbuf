#!/usr/bin/env python3
"""Draws the charts of the README and prints its tables from the raw results: python3 chart.py"""
import csv, os, statistics
from html import escape

os.chdir(os.path.dirname(os.path.abspath(__file__)))
THEMES = {'light': dict(text='#1f2328', soft='#59636e', line='#d1d9e0', c=['#257de0', '#f47230', '#00b894']),
          'dark': dict(text='#f0f6fc', soft='#9198a1', line='#3d444d', c=['#338ced', '#e76624', '#00a888'])}
FONT = '-apple-system,BlinkMacSystemFont,Segoe UI,Noto Sans,DejaVu Sans,Helvetica,Arial,sans-serif'


def load(file):
    runs = {}
    for r in csv.DictReader(open(file)):
        runs.setdefault((r['device'], r['network'], r['traffic'], r['buffer']), []).append(r)
    return runs


class Results:
    def __init__(self, file): self.runs = load(file)
    def of(self, case, buffer, *names): return [sum(float(r[n]) for n in names) for r in self.runs[(*case, buffer)]]
    def speed(self, case, buffer): return statistics.median(self.of(case, buffer, 'upload_mbit_s', 'download_mbit_s'))
    def memory(self, case, buffer): return max(self.of(case, buffer, 'peak_memory_mb'))
    def broken(self, case, buffer): return statistics.median(self.of(case, buffer, 'broken_connections'))


def chart(name, title, notes, groups, buffers, value, relative=False, mark=None, colors=(0, 1, 2)):
    """groups: [(heading, limit, [(case, what, more)])]; one bar for each buffer."""
    left, right, bar, gap = 250, 800, 13, 2
    band = len(buffers) * (bar + gap) + 18
    for mode, t in THEMES.items():
        t = dict(t, c=[t['c'][i] for i in colors])
        o, y = [], 26
        def text(x, y, s, size=13, color='text', extra=''):
            o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{t[color]}" {extra}>{escape(s)}</text>')
        text(0, y, title, 17, extra='font-weight="600"')
        for n in notes:
            y += 19
            text(0, y, n, 13, 'soft')
        y += 28
        x = 0
        for color, (_, label) in zip(t['c'], buffers):
            o.append(f'<rect x="{x}" y="{y-10}" width="12" height="12" rx="3" fill="{color}"/>')
            text(x + 18, y, label)
            x += 40 + 7.6 * len(label)
        y += 14
        top = max(value(c, b) for _, _, cases in groups for c, _, _ in cases for b, _ in buffers)
        plot = right - left - 170
        for heading, most, cases in groups:
            most = None if relative else most
            y += 26
            text(0, y, heading, 13, extra='font-weight="600"')
            y += 14
            start = y
            for case, what, more in cases:
                values = [value(case, b) for b, _ in buffers]
                scale = max(values) if relative else top
                text(0, y + 15, what)
                text(0, y + 32, more, 12, 'soft')
                for i, (b, _) in enumerate(buffers):
                    w, at = max(3, values[i] / scale * plot), y + i * (bar + gap)
                    r = min(4, w / 2)
                    o.append(f'<path d="M{left},{at}h{w-r:.1f}a{r},{r} 0 0 1 {r},{r}v{bar-2*r}a{r},{r} 0 0 1 -{r},{r}h-{w-r:.1f}z" fill="{t["c"][i]}"/>')
                    x = left + w + 7
                    if most and left < left + most / top * plot - 1 and x - 3 < left + most / top * plot < x + 19:
                        x = left + most / top * plot + 7  # not across the line of the limit
                    label = f'{values[i]:,.0f}'
                    text(x, at + 11, label, 12)
                    if mark and mark(case, b):
                        text(x + 7.5 * len(label) + 8, at + 11, mark(case, b), 12, 'soft')
                y += band
            o.append(f'<path d="M{left-.5},{start-4}V{y-12}" stroke="{t["line"]}"/>')
            if most:
                x = left + most / top * plot
                o.append(f'<path d="M{x:.1f},{start-4}V{y-12}" stroke="{t["soft"]}" stroke-width="1.5" stroke-dasharray="6 4"/>')
                text(x + 6, start - 8, f'limit {most} MB', 12, 'soft')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {right} {y+4:.0f}" width="{right}" height="{y+4:.0f}" '
               f'font-family="{FONT}" role="img" aria-label="{escape(title)}">' + '\n'.join(o) + '</svg>\n')
        open(f'{name}-{mode}.svg', 'w').write(svg)


def table(groups, buffers, value, form, head):
    print(f'\n| {head} | ' + ' | '.join(l for _, l in buffers) + ' |\n|---|' + '---:|' * len(buffers))
    for heading, _, cases in groups:
        for case, what, more in cases:
            print(f'| {"Router: " if case[0] == "router" else ""}{what}{", " + more if more else ""} | ' + ' | '.join(form(value(case, b), case, b) for b, _ in buffers) + ' |')


xhttp = Results('xhttp.csv')
BUFFERS = [('1024', 'Fixed 1 MB'), ('256', 'Fixed 256 KB'), ('dyn', 'dynbuf')]
P, R, N = 'iphone', 'router', 'far'
ALL = [('iPhone VPN: the process may use 43 MB', 43, [
    ((P, N, 'up0-down1-stall0'), '1 download', 'nothing else running'),
    ((P, N, 'up0-down20-stall0'), '20 downloads', 'all at full speed'),
    ((P, N, 'up0-down10-stall15'), '10 downloads, 15 paused', 'the paused ones read nothing'),
    ((P, N, 'up10-down0-stall0'), '10 uploads', 'all at full speed'),
    ((P, N, 'up50-down0-stall0'), '50 uploads', 'all at full speed'),
    ((P, N, 'mix-log-down'), '38 mixed downloads', '10 kbit/s to 100 Mbit/s each'),
    ((P, N, 'mix-log-up'), '38 mixed uploads', '10 kbit/s to 100 Mbit/s each'),
    ((P, 'lan', 'up10-down0-stall0'), '10 uploads', 'local network, no delay'),
    ((P, 'home', 'up10-down0-stall0'), '10 uploads', 'on a 50 Mbit/s line'),
    ((P, 'slow', 'up10-down0-stall0'), '10 uploads', 'on a 5 Mbit/s line')]),
    ('Small router: the process may use 36 MB', 36, [
        ((R, N, 'mix-log-both'), '38 mixed, both ways', '10 kbit/s to 100 Mbit/s each'),
        ((R, N, 'up10-down0-stall0'), '10 uploads', 'all at full speed')])]
SHOWN = [(h, l, [c for c in cases if c[0][1] == N and c[1] != '10 uploads']) for h, l, cases in ALL]
broke = lambda case, b: 'connections broke' if xhttp.broken(case, b) else ''

protocols = Results('protocols.csv')
PROTOCOLS = [('hy2plain', 'Hysteria2', ''), ('hy2', 'Hysteria2', 'with Chrome\'s QUIC fingerprint'), ('tuic', 'TUIC', ''),
             ('xhttp3', 'XHTTP', 'over HTTP/3'), ('yamux', 'yamux', 'in VLESS'), ('wireguard', 'WireGuard', '')]
CHANGE = [('before', 'Before'), ('after', 'After')]
PAUSED = [(h, l, [((dev, N, p + ':up0-down10-stall15'), a, b) for p, a, b in PROTOCOLS])
          for h, l, dev in (('iPhone VPN: the process may use 43 MB', 43, P), ('Small router: the process may use 36 MB', 36, R))]
broke2 = lambda case, b: 'connections broke' if max(protocols.of(case, b, 'broken_connections')) else ''

if __name__ == '__main__':
    chart('speed', 'Speed: longer is better',
          ['All connections together, in Mbit/s. In each group the longest bar is the fastest of the three,',
           'so compare bars within a group, not between groups.'],
          SHOWN, BUFFERS, xhttp.speed, relative=True, mark=broke)
    chart('memory', 'Peak memory: shorter is better',
          ['The most memory the process held at any moment, in MB. Past the dashed line',
           'iOS or the router would end it, so connections are closed to save it.'],
          SHOWN, BUFFERS, xhttp.memory, mark=broke)
    print('### Speed'); table(ALL, BUFFERS, xhttp.speed, lambda v, *_: f'{v:,.0f}', 'Mbit/s, higher is better')
    print('\n### Memory'); table(ALL, BUFFERS, xhttp.memory, lambda v, c, b: f'{v:.0f}' + (f' ({xhttp.broken(c, b):.0f} broken)' if xhttp.broken(c, b) else ''), 'MB, lower is better')
    chart('protocols-speed', 'Speed of 10 downloads while 15 other apps are paused: longer is better',
          ['The 10 running downloads together, in Mbit/s. Compare the two bars of one protocol,', 'not one protocol with another.'],
          PAUSED, CHANGE, protocols.speed, relative=True, mark=broke2, colors=(0, 2))
    chart('protocols-memory', 'Peak memory of the same runs: shorter is better',
          ['The most memory the process held at any moment, in MB. Past the dashed line', 'iOS or the router would end it, so connections are closed to save it.'],
          PAUSED, CHANGE, protocols.memory, mark=broke2, colors=(0, 2))
    both = lambda v, c, b: f'{v:,.0f} / {protocols.memory(c, b):.0f} MB' + (' (broke)' if broke2(c, b) else '')
    print('\n### Protocols'); table(PAUSED, CHANGE, protocols.speed, both, 'Mbit/s / peak memory')
