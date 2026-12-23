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
motion = """<style>
@media (prefers-reduced-motion: no-preference) {
  #ring {animation: breathe 5s ease-in-out infinite}
}
@keyframes breathe {0%,100% {opacity:.58} 50% {opacity:1}}
</style>"""
header = '<svg xmlns="http://www.w3.org/2000/svg" width="930" height="300" viewBox="0 0 620 200">'
card = ['''<rect x=".6" y=".6" width="618.8" height="198.8" rx="14" fill="#0e1524" stroke="#2a3548"/>
<path d="M207 40v120M413 40v120" stroke="#2b364a"/>
<path id="ring" d="M296 32a40 40 0 1 0 28 0" fill="none" stroke="#71e5d0" stroke-width="3" stroke-linecap="round"/>
<path fill="#71e5d0" fill-rule="evenodd" d="M311 15c2 12-6 12-7 6-9 13 0 21 8 19 11-3 9-17-1-25z M315 27c-2 5-9 3-9 8 1 5 12 4 9-8z"/>
<g text-anchor="middle" font-family="-apple-system,Segoe UI,Arial,sans-serif">''']
for i, (label, value, dates) in enumerate(columns):
    x = 104 + 206*i
    color = '#71e5d0' if i == 1 else '#eff4fc'
    card.append(f'<text x="{x}" y="82" font-size="36" font-weight="600" fill="{color}">{value}</text>')
    card.append(f'<text x="{x}" y="139" font-size="17" font-weight="600" fill="{color}">{label}</text>')
    card.append(f'<text x="{x}" y="165" font-size="14" fill="#a4b4ca">{dates}</text>')
card.append('</g></svg>')
for name, style in [('streak.svg', motion), ('streak-still.svg', '')]:
    Path(name).write_text(header + style + '\n'.join(card))
print(columns)
