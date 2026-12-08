# Entry point: python scripts/build.py
# Fetches the public numbers, draws every SVG into assets/ and writes README.md.
#   --offline   draws from the copy saved in scripts/state.json (no network, state.json untouched)
# Nothing is written unless every card could be drawn. A source that fails is drawn from its saved copy;
# the run exits non-zero when a source has not been fetched for more than 3 days, so the Action goes red.
import argparse
import json
import os
import sys
from datetime import date, datetime, timezone

import cards
import fetch
import readme
import stats
from svgkit import HERE, THEMES

ROOT = os.path.dirname(HERE)
STATE = os.path.join(HERE, "state.json")
KB_LIMIT = 150


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf8") as f:
        return json.load(f)


def make_assets(data, P):
    today = date.fromisoformat(data["today"])
    out, graphs = {}, None
    for t in THEMES:
        out[f"hero-{t}.svg"] = cards.hero(t, P)
        out[f"hero-phone-{t}.svg"] = cards.hero_phone(t, P)
        for l in P["links"]:
            out[f"badge-{l['id']}-{t}.svg"] = cards.badge(t, l)
        out[f"whoami-{t}.svg"] = cards.whoami(t, P, today)
        out[f"whoami-phone-{t}.svg"] = cards.whoami(t, P, today, phone=True)
        for key, title, chip, fill in (("built", "What I've built", f"{len(P['projects'])} projects", "amber"),
                                       ("stack", "Tech stack", "what I work with", "violet"),
                                       ("writing", "Writing", "articles on LinkedIn and Medium", "green")):
            out[f"label-{key}-{t}.svg"] = cards.label(t, title, chip, fill)
            out[f"label-{key}-phone-{t}.svg"] = cards.label_phone(t, title, fill)
        for p in P["projects"]:
            out[f"project-{p['id']}-{t}.svg"] = cards.project(t, p)
            out[f"project-{p['id']}-phone-{t}.svg"] = cards.project_phone(t, p)
        out[f"stack-{t}.svg"] = cards.stack(t, P)
        out[f"stack-phone-{t}.svg"] = cards.stack(t, P, phone=True)
        for a in P["articles"]:
            out[f"article-{a['id']}-{t}.svg"] = cards.article(t, a)
            out[f"article-{a['id']}-phone-{t}.svg"] = cards.article_phone(t, a)
        out[f"github-{t}.svg"] = stats.github_board(t, data, P)
        out[f"github-phone-{t}.svg"] = stats.github_board_phone(t, data, P)
        svgs, graphs = stats.make_graphs(t, data, P)
        out.update(svgs)
    return out, graphs


def run(offline=False, today=None):
    P = load(os.path.join(ROOT, "profile.json"))
    state = load(STATE, {})
    today = today or datetime.now(timezone.utc).date()
    data, new_state, notes = fetch.collect(P, today, state, offline=offline)
    svgs, graphs = make_assets(data, P)
    files, warnings = {}, []
    for name, s in svgs.items():
        files[f"assets/{name}"] = s.render()
        if s.overflow:
            warnings.append(f"{name}: text runs past the edge: {s.overflow}")
        kb = len(files[f"assets/{name}"]) // 1024
        if kb > KB_LIMIT:
            warnings.append(f"{name}: {kb} KB is over {KB_LIMIT} KB")
    files["README.md"] = readme.render(data, P, graphs).rstrip("\n") + "\n"

    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)
    for old in os.listdir(assets):
        if old.endswith(".svg") and f"assets/{old}" not in files:
            os.remove(os.path.join(assets, old))
    for rel, text in files.items():
        with open(os.path.join(ROOT, rel), "w", encoding="utf8", newline="\n") as f:
            f.write(text)
    if not offline:
        new_state["contrib"] = {k: v for k, v in sorted(new_state["contrib"].items()) if v}   # only active days
        with open(STATE, "w", encoding="utf8", newline="\n") as f:
            json.dump(new_state, f, indent=1)
            f.write("\n")

    c, r = data["contrib"], data["repos"]
    print(f"built {len(svgs)} SVGs for {today} ({'offline' if offline else 'live'})")
    for what, how in notes:
        print(f"  {what}: {how}")
    print(f"  contributions: {c['last_year']} last year, {c['all_time']} since {c['since_year']}; "
          f"streak {c['current_streak']['days']} (best {c['longest_streak']['days']}); "
          f"repos {r['repos']}, stars {r['stars']}, followers {r['followers']}")
    for w in warnings:
        print(f"  WARNING {w}")
    return fetch.stale_sources(new_state.get("good", {}), today)


def main():
    ap = argparse.ArgumentParser(description="Draw the profile cards and write README.md")
    ap.add_argument("--offline", action="store_true", help="draw from scripts/state.json, no network")
    args = ap.parse_args()
    try:
        stale = run(offline=args.offline)
    except fetch.SourceError as e:
        print(f"build stopped, nothing was written: {e}", file=sys.stderr)
        return 1
    if stale and not args.offline:
        print("::error::not fetched for more than %d days: %s" % (fetch.STALE_AFTER_DAYS, ", ".join(f"{k} (last {d})" for k, d in stale)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
