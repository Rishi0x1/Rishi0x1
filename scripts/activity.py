"""Render lifetime GitHub contribution streaks using public calendar dates."""
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
import json
import subprocess


def user(fields):
    query = '{user(login:"Rishi0x1") {' + fields + '}}'
    response = subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query='+query])
    return json.loads(response)['data']['user']


today = datetime.now(timezone.utc).date()
account = user('createdAt contributionsCollection { contributionYears }')
created = date.fromisoformat(account['createdAt'][:10])
years = set(account['contributionsCollection']['contributionYears']) | {today.year}
active = {}
for year in sorted(years):
    end = min(today, date(year, 12, 31))
    data = user(f'contributionsCollection(from:"{year}-01-01T00:00:00Z", '
                f'to:"{end}T23:59:59Z") '
                '{ contributionCalendar { weeks { contributionDays { date contributionCount } } } }')
    for week in data['contributionsCollection']['contributionCalendar']['weeks']:
        for day in week['contributionDays']:
            d = date.fromisoformat(day['date'])
            if d.year == year and d <= today and day['contributionCount']:
                active[d] = day['contributionCount']

# Group consecutive dates across calendar years. Today can still be in progress.
runs = []
for d in sorted(active):
    if runs and d == runs[-1][-1] + timedelta(days=1):
        runs[-1].append(d)
    else:
        runs.append([d])
current = runs[-1] if runs and runs[-1][-1] >= today - timedelta(days=1) else []
longest = max(runs, key=len, default=[])


def span(run):
    if not run:
        return today.strftime('%b %-d')
    first, last = run[0], run[-1]
    fmt = '%b %-d' if first.year == today.year else '%b %-d, %Y'
    if first == last:
        return first.strftime(fmt)
    if first.year != last.year:
        return first.strftime('%b %-d, %y') + ' – ' + last.strftime('%b %-d, %y')
    return first.strftime('%b %-d') + ' – ' + last.strftime(fmt)


total = sum(active.values())
columns = [
    ('Total Contributions', f'{total:,}', created.strftime('%b %-d, %Y')+' – Present'),
    ('Current Streak', len(current), span(current)),
    ('Longest Streak', len(longest), span(longest)),
]
motion = """
<style>
@media (prefers-reduced-motion:no-preference) {
  .orbit {animation:spin 4s linear infinite}
  .ticks {animation:spin 36s linear infinite reverse}
  .fire {transform-origin:310px 51px;animation:burn 1.4s infinite ease-in-out}
  .spark {animation:rise 1.8s ease-out infinite}
  .charge {animation:send 4s infinite ease-in-out}
  .shock {animation:expand 4s infinite ease-out}
  .value {animation:lift 4s ease-in-out infinite}
  .core {animation-delay:1s}
  .rim {animation:trace 14s linear infinite}
}
.orbit,.ticks,.shock {transform-origin:310px 91px}
@keyframes trace {to{stroke-dashoffset:-1000}}
@keyframes spin {to{transform:rotate(360deg)}}
@keyframes burn {
  0%,100% {transform:skewX(-4deg) scale(.99,1)}
  28% {transform:skewX(6deg) scale(.93,1.15)}
  55% {transform:skewX(-2deg) scale(1.07,.92)}
  76% {transform:skewX(4deg) scale(.96,1.08)}
}
@keyframes rise {0%{opacity:0}25%{opacity:1}100%{transform:translate(4px,-24px);opacity:0}}
@keyframes send {0%{stroke-dashoffset:100}29%,100%{stroke-dashoffset:-22}}
@keyframes expand {0%,26%{opacity:0}27%{opacity:.85;transform:scale(.93)}50%,100%{opacity:0;transform:scale(1.55)}}
@keyframes lift {0%,18%,100%{transform:translateY(0)}8%{transform:translateY(-3px);fill:#fff}}
</style>"""
parts = ['''<defs>
<linearGradient id="arc" x2=".75" y2="1"><stop stop-color="#61ffdc"/><stop offset=".49" stop-color="#57b6ff"/><stop offset="1" stop-color="#b687ff"/></linearGradient>
<linearGradient id="heat" x2="0" y2="1"><stop stop-color="#ffe7a1"/><stop offset=".45" stop-color="#ff9464"/><stop offset="1" stop-color="#ff526d"/></linearGradient>
<radialGradient id="night"><stop stop-color="#282049"/><stop offset=".62" stop-color="#111934"/><stop offset="1" stop-color="#090f20"/></radialGradient>
<filter id="halo" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3"/></filter>
<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r=".8" fill="#708abd" opacity=".23"/></pattern>
<path id="flame" d="M310 52C290 51 296 33 301 29Q301 36 305 36C313 30 307 24 311 17Q324 28 319 39Q323 37 324 32C329 45 320 52 310 52"/>
</defs>
<rect x="1" y="1" width="618" height="242" rx="15" fill="url(#night)" stroke="#374f75"/>
<rect width="620" height="244" rx="15" fill="url(#dots)"/>
<g stroke="url(#arc)" fill="none">
<rect x="1" y="1" width="618" height="242" rx="15" pathLength="1000" class="rim" stroke-width="2" stroke-dasharray="85 415"/>
<circle cx="310" cy="91" r="50" stroke-width="10" opacity=".5" filter="url(#halo)"/>
<circle cx="310" cy="91" r="50" stroke-width="4"/>
<circle class="shock" cx="310" cy="91" r="50" opacity="0"/>
</g>
<path d="M207 61V194M413 61V194" stroke="#364262"/>
<circle class="ticks" cx="310" cy="91" r="59" fill="none" stroke="#96bcff" opacity=".65" stroke-width="4" stroke-dasharray="1 6.72"/>''']
for mirror in ('','translate(620 0) scale(-1 1)'):
    parts.append(f'''<g transform="{mirror}">
    <g fill="none" stroke-linecap="round">
      <path id="wire{int(bool(mirror))}" d="M33 50H142L166 26H221L260 65" stroke="#364e74"/>
      <path class="charge" pathLength="100" stroke-dasharray="22 120" stroke-dashoffset="100" stroke="#7affeb" stroke-width="2" d="M33 50H142L166 26H221L260 65"/>
    </g>
    <circle cx="33" cy="50" r="3" fill="#63e4dc"/>
    <circle cx="166" cy="26" r="2" fill="#a69aff"/>
    <circle cx="207" cy="108" r="3" fill="#779de5"/>
    </g>''')
parts.append('''<g class="orbit">''')
for angle, color in [(0,'#79ffed'),(180,'#d1aaff')]:
    parts.append(f'<g transform="rotate({angle} 310 91)" fill="{color}">')
    for j in range(15):
        parts.append(f'<circle cx="360" cy="91" r="{4-j*.23}" opacity="{1-j*.064}" transform="rotate({-j*4} 310 91)"/>')
    parts.append('<circle cx="360" cy="91" r="7" filter="url(#halo)"/><circle cx="360" cy="91" r="3.5" fill="white"/></g>')
parts.append('''</g>
<circle cx="310" cy="37" r="19" fill="#131a36"/>
<g class="fire">
<use href="#flame" fill="#ff6845" opacity=".55" filter="url(#halo)"/>
<use href="#flame" fill="url(#heat)"/>
<path fill="#fff2bd" d="M310 51Q301 47 309 40L313 34Q324 47 310 51"/>
</g>''')
for j,x in enumerate([300,314,319,306,294,324]):
    parts.append(f'<circle class="spark" style="animation-delay:-{j*.31}s" cx="{x}" cy="32" r="1.5" fill="#ffd089" opacity="0"/>')
parts.append('<g text-anchor="middle" font-family="Arial,sans-serif">')
for i,(label,value,dates) in enumerate(columns):
    x = 104 + 206*i
    color = '#ccacff' if i==1 else '#83bdff'
    parts.append(f'<text class="value {"core" if i==1 else ""}" x="{x}" y="104" font-weight="700" font-size="38" fill="{color}">{value}</text>')
    parts.append(f'<text x="{x}" y="{179 if i==1 else 145}" font-weight="600" font-size="17" fill="{color}">{label}</text>')
    parts.append(f'<text x="{x}" y="{210 if i==1 else 179}" font-size="14" fill="#69eada">{dates}</text>')
parts.append('</g></svg>')
header = '<svg xmlns="http://www.w3.org/2000/svg" width="930" height="366" viewBox="0 0 620 244">'
for name, style in [('streak-pulse.svg', motion), ('activity-still.svg', '')]:
    Path(name).write_text(header+style+'\n'.join(parts))
print(columns)
