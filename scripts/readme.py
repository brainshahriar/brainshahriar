# Writes README.md, so every picture's alt text carries the same numbers as the picture.
# Each image is a <picture>: dark + phone first, then phone, then dark, then the light desktop <img>
# (a browser takes the first <source> whose media query matches).
from datetime import date
from html import escape

from cards import article_label, hero_label, project_label, stack_label, whoami_label
from stats import board_label, fmt


def picture(name, width, alt, phone=True):
    a = f"assets/{name}"
    srcs = []
    if phone:
        srcs += [f'<source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="{a}-phone-dark.svg">',
                 f'<source media="(max-width: 600px)" srcset="{a}-phone-light.svg">']
    srcs.append(f'<source media="(prefers-color-scheme: dark)" srcset="{a}-dark.svg">')
    size = f'height="{width[1:]}"' if width.startswith("h") else f'width="{width}"'
    return f'<picture>{"".join(srcs)}<img src="{a}-light.svg" {size} alt="{escape(alt, quote=True)}"></picture>'


def link(url, inner):
    return f'<a href="{escape(url, quote=True)}">{inner}</a>'


def render(data, P, graphs):
    today = date.fromisoformat(data["today"])
    out = [link(P["sticker"]["url"], picture("hero", "100%", hero_label(P))), ""]
    out += ['<p align="center">',
            *[link(l["url"], picture(f"badge-{l['id']}", "h44", f"{l['label']} {l['handle']}".strip(), phone=False))
              for l in P["links"]],
            "</p>", ""]
    out += [picture("whoami", "100%", whoami_label(P, today)), ""]

    out += [picture("label-built", "100%", "What I've built"), ""]
    out += ['<p align="center">', *[link(p["url"], picture(f"project-{p['id']}", "49%", project_label(p))) for p in P["projects"]],
            "</p>", ""]
    out += [f'<p align="center"><sub>{P["projects_note"]}</sub></p>', ""]

    out += [picture("label-stack", "100%", "Tech stack"), ""]
    out += [picture("stack", "100%", stack_label(P)), ""]

    out += [picture("github", "100%", board_label(data, P)), ""]
    for key, summary, total, title in graphs:
        pic = picture(f"graph-{key}", "100%", title)
        if summary is None:
            out += [pic, ""]
        else:
            out += [f"<details><summary>{summary}: {fmt(total)} contribution{'' if total == 1 else 's'}</summary>", "",
                    pic, "", "</details>", ""]

    out += [picture("label-writing", "100%", "Writing"), ""]
    out += ['<p align="center">', *[link(a["url"], picture(f"article-{a['id']}", "32%", article_label(a))) for a in P["articles"]],
            "</p>", ""]

    second = [a for a in P["accounts"] if a != P["user"]]
    also = " · also on GitHub as " + ", ".join(link(f"https://github.com/{a}", f"@{a}") for a in second) if second else ""
    out += [f'<p align="center"><sub>Cards drawn by {link("scripts/build.py", "scripts/build.py")} · '
            f'numbers redrawn every night by a GitHub Action{also}</sub></p>', ""]
    return "\n".join(out)
