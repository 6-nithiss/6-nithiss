"""Generate a public-data-only GitHub analytics dashboard."""
import collections
import datetime as dt
import html
import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from zoneinfo import ZoneInfo

USER = "6-nithiss"
NOW = dt.datetime.now(dt.timezone.utc)
TZ = ZoneInfo("Asia/Kolkata")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API = "https://api.github.com"
BG, PANEL, BORDER, TEXT, MUTED, BLUE, GREEN = "#0d1117", "#161b22", "#30363d", "#e6edf3", "#8b949e", "#58a6ff", "#3fb950"

def api(path):
    for token in ([TOKEN, ""] if TOKEN else [""]):
        headers = {"Accept":"application/vnd.github+json","User-Agent":"public-profile-dashboard","X-GitHub-Api-Version":"2022-11-28"}
        if token:
            headers["Authorization"] = "Bearer " + token
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, headers=headers), timeout=20) as r:
                return json.load(r)
        except (urllib.error.HTTPError, urllib.error.URLError):
            if not token:
                raise

def paged(path, max_pages=3):
    result = []
    for p in range(1, max_pages+1):
        batch = api(path + ("&" if "?" in path else "?") + f"per_page=100&page={p}")
        result.extend(batch)
        if len(batch) < 100:
            break
    return result

user = api(f"/users/{USER}")
repos = [r for r in paged(f"/users/{USER}/repos?type=owner") if not r.get("private")]
events = paged(f"/users/{USER}/events/public")
events = [e for e in events if e.get("public", True) and e.get("repo",{}).get("name","").lower() != f"{USER}/{USER}".lower()]
languages = collections.Counter()
for r in repos:
    if r["name"].lower() == USER.lower() or r.get("fork"):
        continue
    for lang, size in api(f"/repos/{USER}/{r['name']}/languages").items():
        languages[lang] += size

dates = collections.Counter()
hours = collections.Counter()
weekdays = collections.Counter()
kinds = collections.Counter()
today = NOW.astimezone(TZ).date()
for e in events:
    t = dt.datetime.fromisoformat(e["created_at"].replace("Z","+00:00")).astimezone(TZ)
    dates[t.date()] += 1
    hours[t.hour] += 1
    weekdays[t.weekday()] += 1
    kinds[e["type"]] += 1

svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="760" viewBox="0 0 900 760" role="img" aria-labelledby="title"><title id="title">Public GitHub analytics dashboard for 6-nithiss</title>']
def rect(x,y,w,h,fill=PANEL,stroke=BORDER,rx=9):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')
def text(x,y,s,size=14,color=TEXT,weight=400,anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{html.escape(str(s))}</text>')
def line(x1,y1,x2,y2,color=BORDER):
    svg.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" fill="none"/>')
def panel(x,y,w,h,title):
    rect(x,y,w,h);text(x+17,y+27,title,15,BLUE,600)
def chart(x,y,w,h,counts,labels):
    top=max(1,max(counts,default=0)); slot=w/len(counts)
    line(x,y+h,x+w,y+h)
    for i,c in enumerate(counts):
        bh=(h-14)*c/top; bx=x+i*slot+slot*.24
        if c:
            rect(round(bx,1),round(y+h-bh,1),round(slot*.52,1),round(bh,1),GREEN,"none",2)
        if labels[i]:
            text(round(x+(i+.5)*slot,1),y+h+14,labels[i],9,MUTED,400,"middle")

rect(0,0,900,760,BG,BG,0)
text(20,33,"6-nithiss / GitHub metrics",22,BLUE,700)
text(20,54,"PUBLIC ACTIVITY  ·  DAILY REFRESH  ·  IST",11,MUTED,600)
text(880,33,NOW.strftime("%d %b %Y"),12,MUTED,400,"end")
panel(20,73,420,150,"Account overview")
metrics=[("Public repositories",user.get("public_repos",len(repos))),("Followers",user.get("followers",0)),("Stars received",sum(r.get("stargazers_count",0) for r in repos)),("Forks received",sum(r.get("forks_count",0) for r in repos))]
for i,(k,v) in enumerate(metrics):
    x=37+(i%2)*203;y=129+(i//2)*58
    text(x,y,k,12,MUTED);text(x,y+24,v,23,TEXT,700)
panel(460,73,420,150,"Recent public events")
for i,(k,v) in enumerate([("Push events",kinds["PushEvent"]),("Pull request events",kinds["PullRequestEvent"]),("Issue events",kinds["IssuesEvent"]),("Total events",len(events))]):
    x=477+(i%2)*203;y=129+(i//2)*58
    text(x,y,k,12,MUTED);text(x,y+24,v,23,TEXT,700)
panel(20,239,420,202,"Public activity by hour")
text(37,286,"Event counts · local time (IST)",11,MUTED)
chart(38,300,384,112,[hours[i] for i in range(24)],[f"{i:02}" if i%3==0 else "" for i in range(24)])
panel(460,239,420,202,"Public activity by weekday")
text(477,286,"Event counts · local time (IST)",11,MUTED)
chart(478,300,384,112,[weekdays[i] for i in range(7)],["Mon","Tue","Wed","Thu","Fri","Sat","Sun"])
panel(20,457,420,244,"Recent public activity · 12 weeks")
text(37,504,"Public event history available from GitHub",11,MUTED)
start=today-dt.timedelta(days=today.weekday()+77)
peak=max(1,max(dates.values(),default=0))
for week in range(12):
    for day in range(7):
        d=start+dt.timedelta(days=week*7+day)
        n=dates[d]; x=54+week*29; y=526+day*20
        c="#21262d" if not n else ["#0e4429","#006d32","#26a641","#39d353"][min(3,int(n/peak*3))]
        if d>today:c=BG
        rect(x,y,24,16,c,"none",3)
for i,s in enumerate(["M","T","W","T","F","S","S"]):
    text(43,538+i*20,s,10,MUTED,400,"end")
text(37,686,"No event ≠ no contribution",10,MUTED)
panel(460,457,420,244,"Languages in public repositories")
total=sum(languages.values())
if total:
    colors=["#f1e05a","#3572a5","#e34c26","#563d7c","#89e051","#58a6ff"]
    for i,(lang,n) in enumerate(languages.most_common(6)):
        y=512+i*27
        text(478,y,lang,12)
        rect(590,y-11,200,11,"#21262d","none",3)
        rect(590,y-11,max(1,round(n/total*200,1)),11,colors[i],"none",3)
        text(862,y,f"{100*n/total:.1f}%",11,MUTED,400,"end")
else:
    text(477,535,"No public source languages to report",13,MUTED)
text(477,686,"Excludes forks and profile repository",10,MUTED)
text(20,729,"Source: GitHub public API · Events are not commit totals · Private activity excluded",11,MUTED)
text(20,746,"Recent event history may be limited by GitHub; missing history is not counted.",10,MUTED)
svg.append("</svg>")
Path("github-metrics.svg").write_text("\n".join(svg),encoding="utf-8")
