"""Render GitHub's public contribution calendar as a self-contained profile graphic."""
from datetime import date, timedelta, datetime, timezone
from itertools import groupby
from pathlib import Path
import subprocess
import json

today = datetime.now(timezone.utc).date()
start = today - timedelta(days=364)
query = """query($from: DateTime!, $to: DateTime!) {
  user(login:"Rishi0x1") {
    contributionsCollection(from:$from, to:$to) {
      contributionYears totalPullRequestContributions totalIssueContributions
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""
response = subprocess.check_output([
    'gh', 'api', 'graphql', '-f', 'query='+query,
    '-f', f'from={start}T00:00:00Z', '-f', f'to={today}T23:59:59Z'])
stats = json.loads(response)['data']['user']['contributionsCollection']
calendar = stats['contributionCalendar']['weeks']
days = {date.fromisoformat(d['date']):d['contributionCount']
        for week in calendar for d in week['contributionDays']}
counts = [days[start+timedelta(days=i)] for i in range(365)]
runs = [len(list(g)) for active,g in groupby(counts, bool) if active]
streak = runs[-1] if any(counts[-2:]) else 0
# GitHub limits each contribution query to one year. Sum disjoint calendar years.
fields = []
for year in sorted(set(stats['contributionYears']) | {today.year}):
    end = min(today, date(year, 12, 31))
    fields.append(
        f'y{year}: contributionsCollection(from:"{year}-01-01T00:00:00Z", '
        f'to:"{end}T23:59:59Z") {{ contributionCalendar {{ totalContributions }} }}')
history = '{user(login:"Rishi0x1") {' + ' '.join(fields) + '}}'
years = json.loads(subprocess.check_output([
    'gh', 'api', 'graphql', '-f', 'query='+history]))['data']['user']
total = sum(y['contributionCalendar']['totalContributions'] for y in years.values())
labels = [('Total contributions',total),('Last 365 days',sum(counts)),
          ('Current streak',streak),('Best in 365 days',max(runs,default=0))]
mint, lilac, white, gray = '#67f5da','#c0abff','#f1f7ff','#aec5de'
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="344" viewBox="0 0 960 344">',
       '<title>All-time and yearly GitHub contributions</title>',
       '<rect width="960" height="344" rx="18" fill="#080e1d"/>']
def text(x,y,value,color,size=20,font="monospace"):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-family="{font}">{value}</text>')
text(32,40,'~/activity  ❯  contributions',mint)
text(790,40,today.strftime('%d %b %Y'),gray,17)
for i,(title,n) in enumerate(labels):
    x=32+i*232
    text(x,104,n,white if i<2 else lilac,46)
    if i>=2:
        text(x+len(str(n))*28+8,104,'day' if n==1 else 'days',lilac)
    text(x,135,title,gray,22,'Arial,sans-serif')
text(32,192,'Daily contributions · 12 weeks',white,22,'Arial,sans-serif')
text(525,192,f"{stats['totalPullRequestContributions']} PRs  ·  {stats['totalIssueContributions']} issues  ·  {sum(map(bool,counts[-84:]))} active days",gray,17)
# Each column is one day. Quiet days retain a visible baseline.
positions=[]
for i,n in enumerate(counts[-84:]):
    x=35+i*10.7
    h=4+86*(n/max(1,max(counts[-84:])))**.5
    color=mint if n else '#273850'
    svg.append(f'<rect x="{x:.1f}" y="{302-h:.1f}" width="7" height="{h:.1f}" rx="3" fill="{color}"/>')
    positions.append(f'{x+3.5:.1f} {294-h:.1f}')
for j in range(7):
    text(32+128.4*j,330,(today-timedelta(days=83-12*j)).strftime('%b %d'),gray,15)
Path('activity-still.svg').write_text('\n'.join(svg+['</svg>']))
# A small pixel snake follows the daily totals.
path='M'+' L'.join(positions)
svg.append('<g fill="#b99aff"><style>@media (prefers-reduced-motion:reduce){g{display:none}}</style>')
for i in reversed(range(7)):
    eye='<circle cx="2" cy="-1" r="1.6" fill="#080e1d"/>' if not i else ''
    svg.append(f'<g opacity="{1-i*.1:.1f}"><rect x="-4" y="-4" width="9" height="9" rx="3"/>{eye}<animateMotion dur="18s" begin="-{18-i*.07:.2f}s" calcMode="linear" repeatCount="indefinite" path="{path}"/></g>')
Path('activity.svg').write_text('\n'.join(svg+['</g></svg>']))
print(labels)
