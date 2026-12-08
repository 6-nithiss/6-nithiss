"""Daily dashboard from GitHub's public profile and public REST API."""
import collections
import datetime as dt
import html
from html.parser import HTMLParser
import json
import os
import re
import urllib.request
from pathlib import Path

USER = "6-nithiss"
NOW = dt.datetime.now(dt.timezone.utc)
TOKEN = os.environ.get("GITHUB_TOKEN", "")
BG,PANEL,BORDER,TEXT,MUTED,BLUE,GREEN = "#0d1117","#0d1117","#30363d","#e6edf3","#8b949e","#58a6ff","#3fb950"

def api(path):
    headers = {"Accept":"application/vnd.github+json","User-Agent":"profile-dashboard"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com"+path, headers=headers),timeout=20) as r:
        return json.load(r)

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.tips = {}
        self.tip = None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("td","rect") and a.get("data-date") and a.get("data-level") is not None:
            try:
                d=dt.date.fromisoformat(a["data-date"])
                level=int(a["data-level"])
                count=int(a["data-count"]) if a.get("data-count","").isdigit() else None
                self.days[d]=(level,a.get("id"),count)
            except ValueError:
                pass
        if tag=="tool-tip" and a.get("for"):
            self.tip=a["for"]
            self.tips[self.tip]=""
    def handle_data(self,data):
        if self.tip:
            self.tips[self.tip]+=data
    def handle_endtag(self,tag):
        if tag=="tool-tip":
            self.tip=None

def public_calendar():
    # Deliberately anonymous: never send the workflow credential to this page.
    req=urllib.request.Request(f"https://github.com/users/{USER}/contributions",headers={"User-Agent":"Mozilla/5.0","Accept":"text/html","Accept-Language":"en-US,en;q=0.9"})
    with urllib.request.urlopen(req,timeout=25) as r:
        source=r.read().decode("utf-8")
    p=Calendar()
    p.feed(source)
    if len(p.days)<300:
        raise ValueError("Public contribution calendar missing or incomplete")
    days={}
    for d,(level,ident,count) in p.days.items():
        if count is None:
            tip=p.tips.get(ident,"").strip()
            m=re.search(r"([\d,]+) contributions?\b",tip,re.I)
            if m:
                count=int(m.group(1).replace(",",""))
            elif level==0:
                count=0
        days[d]=(level,count)
    return days

user=api(f"/users/{USER}")
try:
    days=public_calendar()
except Exception as exc:
    print("Contribution calendar unavailable:",type(exc).__name__)
    days={}
known=bool(days) and all(c is not None for _,c in days.values())
total=sum(c for _,c in days.values()) if known else None
active=sum(1 for level,_ in days.values() if level>0)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="535" viewBox="0 0 900 535" role="img"><title>GitHub profile metrics and public contribution calendar</title>']
def rect(x,y,w,h,fill,stroke="none",rx=0):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')
def text(x,y,s,size=14,color=TEXT,weight=400,anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{html.escape(str(s))}</text>')
def poly(points,color):
    svg.append('<polygon points="'+ " ".join(f"{x:.1f},{y:.1f}" for x,y in points)+'" fill="'+color+'"/>')
def line(x1,y1,x2,y2):
    svg.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{BORDER}" fill="none"/>')

rect(0,0,900,535,BG)
text(24,38,"@"+USER,25,BLUE,700)
text(24,63,"Building what doesn't exist yet.",16,TEXT)
text(875,36,"GITHUB / LIVE METRICS",11,MUTED,600,"end")
text(875,58,NOW.strftime("%d %b %Y"),11,MUTED,400,"end")
line(24,82,876,82)
for i,(label,value) in enumerate([("Contributions",total if total is not None else "—"),("Active days",active if days else "—"),("Public repositories",user.get("public_repos","—")),("GitHub since",user.get("created_at","")[:4] or "—")]):
    x=24+i*216
    text(x,108,label,13,MUTED)
    text(x,143,value,29,TEXT,700)
line(24,165,876,165)
text(24,191,"Contribution landscape",16,BLUE,600)
text(875,191,"ROLLING YEAR / PUBLIC PROFILE",11,MUTED,400,"end")
if days:
    first=min(days)
    first=first-dt.timedelta(days=(first.weekday()+1)%7)
    last=max(days)
    # Isometric geometry, newest weeks to the right.
    for d,(level,count) in sorted(days.items()):
        offset=(d-first).days
        w,day=divmod(offset,7)
        x=91+w*12.7-day*8.6
        y=248+w*1.65+day*8.4
        h=[0,5,12,22,34][min(4,max(0,level))]
        top=["#21262d","#0e4429","#006d32","#26a641","#39d353"][min(4,max(0,level))]
        a=(x,y-h); b=(x+11,y+2-h); c=(x+4,y+9-h); e=(x-7,y+7-h)
        if h:
            poly([e,c,(c[0],c[1]+h),(e[0],e[1]+h)],"#125b36")
            poly([c,b,(b[0],b[1]+h),(c[0],c[1]+h)],"#0e4429")
        poly([a,b,c,e],top)
    text(24,405,first.strftime("%b %Y"),11,MUTED)
    text(875,405,last.strftime("%b %Y"),11,MUTED,400,"end")
else:
    text(24,282,"Public contribution calendar unavailable",17,MUTED)
    text(24,309,"GitHub's native calendar remains the source of truth.",13,MUTED)
line(24,426,876,426)
text(24,451,"Contribution visibility",15,BLUE,600)
text(24,475,"Only counts visible on the public profile are included. Private repository details are never accessed.",12,MUTED)
text(24,506,"Source: GitHub public profile and REST API  /  Daily refresh",11,MUTED)
svg.append("</svg>")
Path("github-metrics.svg").write_text("\n".join(svg),encoding="utf-8")
