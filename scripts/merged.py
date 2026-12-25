"""Refresh the five latest public merges outside my own repositories."""
from datetime import date
from html import escape
import json
from pathlib import Path
import subprocess

query = """
query($endCursor: String) {
  user(login:"Rishi0x1") {
    pullRequests(states:MERGED, first:100, after:$endCursor) {
      pageInfo { hasNextPage endCursor }
      nodes { number title mergedAt repository { nameWithOwner visibility } }
    }
  }
}"""
pulls = []
cursor = []
while True:
    result = json.loads(subprocess.check_output(
        ["gh", "api", "graphql", "-f", "query=" + query, *cursor]))
    page = result["data"]["user"]["pullRequests"]
    for pr in page["nodes"]:
        repo = pr["repository"]
        if repo and repo["visibility"] == "PUBLIC" and not repo["nameWithOwner"].lower().startswith("rishi0x1/"):
            pulls.append(pr)
    if not page["pageInfo"]["hasNextPage"]:
        break
    cursor = ["-f", "endCursor=" + page["pageInfo"]["endCursor"]]
if not pulls:
    raise SystemExit("No public merges found. Keeping existing section.")

rows = ["<table>", "<tr><th>Repository</th><th>Contribution</th><th>Merged</th></tr>"]
for pr in sorted(pulls, key=lambda p: p["mergedAt"], reverse=True)[:5]:
    name = escape(pr["repository"]["nameWithOwner"])
    number = int(pr["number"])
    url = "https://github.com/" + name
    title = escape(" ".join(pr["title"].split()))
    if (name.lower(), number) == ("zerodha/kite-cli", 97):
        title = "Stop installation if a directory already exists at the Kite executable path"
    merged = date.fromisoformat(pr["mergedAt"][:10]).strftime("%b %d, %Y")
    rows.append(f'<tr><td><a href="{url}">{name}</a></td>'
                f'<td><a href="{url}/pull/{number}">#{number}</a> · {title}</td>'
                f'<td>{merged}</td></tr>')
rows.append("</table>")

readme = Path("README.md")
before, rest = readme.read_text().split("<!-- merged:start -->")
_, after = rest.split("<!-- merged:end -->")
readme.write_text(before + "<!-- merged:start -->\n" + "\n".join(rows)
                  + "\n<!-- merged:end -->" + after)
