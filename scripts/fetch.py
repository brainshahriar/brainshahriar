# Fetches every number the profile shows, from public GitHub pages only. No secret is needed; GITHUB_TOKEN,
# when set (the Action sets it), only lifts the REST API rate limit.
#
# Contributions come from the public calendar pages (github.com/users/<user>/contributions?from=&to=), one per
# calendar year per account. Repos, stars and followers come from the REST API, or from the public profile
# pages when the API refuses (it allows 60 calls an hour per IP without a token).
# Every good result is saved in scripts/state.json; a source that fails is drawn from that copy instead.
import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, timedelta
from html import unescape

UA = "profile-card-build (github.com/brainshahriar/brainshahriar)"
STALE_AFTER_DAYS = 3


class SourceError(Exception):
    pass


def get(url, accept_json=False):
    headers = {"User-Agent": UA}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    if accept_json:
        headers["Accept"] = "application/vnd.github+json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            body = r.read().decode("utf8")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise SourceError(f"{url}: {e}")
    return json.loads(body) if accept_json else body


# ----------------------------------------------------------------------------- contributions
_CELL = re.compile(r'<td\b[^>]*\bdata-date="(\d{4}-\d\d-\d\d)"[^>]*\bid="([^"]+)"')
_TIP = re.compile(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>')
_HEAD = re.compile(r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contributions?', re.S)


def parse_calendar(html, year):
    """{iso date: count} for one calendar year. Counts come from each day's tooltip ("No contributions on ...",
    "3 contributions on ..."). The page's own total must equal the sum of the days, or the markup changed."""
    tips = {k: " ".join(unescape(v).split()) for k, v in _TIP.findall(html)}
    cells = _CELL.findall(html)
    m = _HEAD.search(html)
    if not cells or not m:
        raise SourceError(f"{year}: contribution calendar not found in the page")
    days = {}
    for d, cid in cells:
        t = re.match(r"(No|[\d,]+) contributions? on", tips.get(cid, ""))
        if not t:
            raise SourceError(f"{year}: unreadable tooltip for {d}: {tips.get(cid)!r}")
        if d.startswith(str(year)):
            days[d] = 0 if t.group(1) == "No" else int(t.group(1).replace(",", ""))
    heading = int(m.group(1).replace(",", ""))
    if sum(days.values()) != heading:
        raise SourceError(f"{year}: the page says {heading} contributions but its days add up to {sum(days.values())}")
    return days


def fetch_contributions(accounts, since_year, today):
    """Daily counts of every account added together, from Jan 1 of since_year to today."""
    total = {}
    for user in accounts:
        for year in range(since_year, today.year + 1):
            html = get(f"https://github.com/users/{user}/contributions?from={year}-01-01&to={year}-12-31")
            for d, n in parse_calendar(html, year).items():
                if d <= today.isoformat():
                    total[d] = total.get(d, 0) + n
    return total


def streaks(days, today):
    """(current, longest), each {"days", "start", "end"}. No contribution yet today does not end the streak."""
    d = today if days.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    cur = {"days": 0, "start": None, "end": d.isoformat()}
    while days.get(d.isoformat(), 0) > 0:
        cur["days"] += 1
        cur["start"] = d.isoformat()
        d -= timedelta(days=1)
    best = {"days": 0, "start": None, "end": None}
    run, start, prev = 0, None, None
    for k in sorted(k for k, v in days.items() if v > 0):
        dk = date.fromisoformat(k)
        run, start = (run + 1, start) if prev and dk - prev == timedelta(days=1) else (1, dk)
        if run > best["days"]:
            best = {"days": run, "start": start.isoformat(), "end": dk.isoformat()}
        prev = dk
    return cur, best


def contrib_summary(days, today, since_year):
    year_ago = today - timedelta(days=365)
    cur, best = streaks(days, today)
    return {
        "days": days,
        "last_year": sum(v for k, v in days.items() if k > year_ago.isoformat()),
        "all_time": sum(days.values()),
        "since_year": since_year,
        "current_streak": cur,
        "longest_streak": best,
    }


# ----------------------------------------------------------------------------- repos, stars, followers
def _repos_api(user):
    u = get(f"https://api.github.com/users/{user}", True)
    repos, page = [], 1
    while True:
        batch = get(f"https://api.github.com/users/{user}/repos?type=owner&per_page=100&page={page}", True)
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]
    return {"repos": len(own), "stars": sum(r["stargazers_count"] for r in own), "followers": u["followers"]}


def _repos_html(user):
    """The same three numbers read from the public profile pages (the API's fallback)."""
    count, stars, page = 0, 0, 1
    followers = None
    while page <= 20:
        html = get(f"https://github.com/{user}?tab=repositories&type=source&page={page}")
        if followers is None:
            m = re.search(r'tab=followers">.*?<span class="text-bold[^"]*">([\d.,k]+)</span>', html, re.S)
            followers = _num(m.group(1)) if m else None
        count += len(re.findall(r'itemprop="name codeRepository"', html))
        stars += sum(_num(n) for n in re.findall(r'/stargazers">\s*<svg.*?</svg>\s*([\d.,k]+)\s*</a>', html, re.S))
        if 'rel="next"' not in html:
            break
        page += 1
    if followers is None:
        raise SourceError(f"{user}: followers not found on the profile page")
    return {"repos": count, "stars": stars, "followers": followers}


def _num(s):
    s = s.replace(",", "")
    return round(float(s[:-1]) * 1000) if s.endswith("k") else int(s)


def fetch_repos(accounts):
    """Repos and stars of every account added together; followers of the first (the profile's own)."""
    out = {"repos": 0, "stars": 0, "followers": 0, "via": []}
    for i, user in enumerate(accounts):
        try:
            r, via = _repos_api(user), "api"
        except (SourceError, KeyError, TypeError):
            r, via = _repos_html(user), "profile page"
        out["repos"] += r["repos"]
        out["stars"] += r["stars"]
        if i == 0:
            out["followers"] = r["followers"]
        out["via"].append(f"{user}: {via}")
    return out


# ----------------------------------------------------------------------------- collect
def collect(P, today, state, offline=False):
    """(data, new state, notes). Each source falls back to its saved copy in state when it fails."""
    state = state or {}
    good = dict(state.get("good", {}))
    notes, new = [], dict(state)
    sources = {
        "contrib": lambda: fetch_contributions(P["accounts"], P["since_year"], today),
        "repos": lambda: fetch_repos(P["accounts"]),
    }
    for key, fn in sources.items():
        if offline:
            if key not in state:
                raise SourceError(f"--offline needs a saved copy of {key} in state.json")
            notes.append((key, "saved copy (offline)"))
            continue
        try:
            new[key] = fn()
            good[key] = today.isoformat()
            notes.append((key, "live" + (f" ({', '.join(new[key]['via'])})" if key == "repos" else "")))
        except SourceError as e:
            if key not in state:
                raise
            notes.append((key, f"FAILED, drawn from the copy of {good.get(key)}: {e}"))
    new["good"] = good
    data = {
        "today": today.isoformat(),
        "contrib": contrib_summary(new["contrib"], today, P["since_year"]),
        "repos": new["repos"],
    }
    return data, new, notes


def stale_sources(good, today):
    return [(k, d) for k, d in good.items() if (today - date.fromisoformat(d)).days > STALE_AFTER_DAYS]
