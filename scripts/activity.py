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
blue, purple, teal = '#70a5ff', '#bf91f3', '#38daca'
card = ['''<svg xmlns="http://www.w3.org/2000/svg" width="930" height="366" viewBox="0 0 620 244">
<rect x=".6" y=".6" width="618.8" height="242.8" rx="6" fill="#1a1b27" stroke="#e5e7eb"/>
<path d="M207 34v179M413 34v179" stroke="#b6b6bd"/>
<path d="M294 41a50 50 0 1 0 32 0" fill="none" stroke="#70a5ff" stroke-width="6"/>
<path fill="#70a5ff" fill-rule="evenodd" d="M311 24c2 13-7 14-7 6-10 15 1 24 9 21 10-3 9-19-2-27z M315 37c-2 5-10 3-9 8 1 5 12 4 9-8z"/>
<g text-anchor="middle" font-family="Arial,sans-serif">''']
columns = [
    ('Total Contributions', f'{total:,}', created.strftime('%b %-d, %Y')+' – Present'),
    ('Current Streak', len(current), span(current)),
    ('Longest Streak', len(longest), span(longest)),
]
for i, (label, value, dates) in enumerate(columns):
    x = 104 + 206*i
    color = purple if i == 1 else blue
    card.append(f'<text x="{x}" y="100" font-weight="700" font-size="35" fill="{color}">{value}</text>')
    card.append(f'<text x="{x}" y="{175 if i==1 else 145}" font-weight="{700 if i==1 else 400}" font-size="18" fill="{color}">{label}</text>')
    card.append(f'<text x="{x}" y="{208 if i==1 else 183}" font-size="14" fill="{teal}">{dates}</text>')
card.append('</g></svg>')
for name in ('activity.svg', 'activity-still.svg'):
    Path(name).write_text('\n'.join(card))
print(columns)
