# The profile cards: hero, link badges, section labels, the whoami terminal, project cards, article tiles and
# the tech-stack board. Each function returns an Svg. Desktop boards are 880 wide; phone variants are 440 wide
# with bigger text (a phone shows the README column at about 330 px). Cards shown side by side (projects at
# 49%, articles at 32%) keep the same viewBox on a phone and draw fewer, bigger words.
from datetime import date

from svgkit import TOKENS, Svg, fit, text_width, wrap

NBSP = " "


def long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def years_since(iso, today):
    return int((today - date.fromisoformat(iso)).days // 365.25)


# ----------------------------------------------------------------------------- icons
# 24 x 24, drawn with the ink outline. Second value: True fills with the given token, "ink" fills with ink,
# False leaves the shape open.
ICONS = {
    "calendar": [("M5 5H19A2 2 0 0 1 21 7V19A2 2 0 0 1 19 21H5A2 2 0 0 1 3 19V7A2 2 0 0 1 5 5Z", True),
                 ("M3 10H21", False), ("M8 3V7", False), ("M16 3V7", False)],
    "flame": [("M12 3C13 7 18 9.5 18 14.5A6 6 0 0 1 6 14.5C6 11.8 7.6 10.2 8.8 8.4C9.6 10 10.6 10.6 11.6 10.2C12.6 8.4 12.4 5.6 12 3Z", True)],
    "trophy": [("M7 4H17V9.5A5 5 0 0 1 7 9.5Z", True), ("M7 6H4.5V8A3 3 0 0 0 7.4 11", False),
               ("M17 6H19.5V8A3 3 0 0 1 16.6 11", False), ("M12 14.5V18.5", False), ("M8 20.5H16", False)],
    "chart": [("M4 20V13H8V20Z", True), ("M10 20V5H14V20Z", True), ("M16 20V9H20V20Z", True)],
    "folder": [("M3 7A2 2 0 0 1 5 5H9L11 7.5H19A2 2 0 0 1 21 9.5V18A2 2 0 0 1 19 20H5A2 2 0 0 1 3 18Z", True)],
    "star": [("M12 3L14.7 8.6L20.8 9.5L16.4 13.8L17.4 19.9L12 17L6.6 19.9L7.6 13.8L3.2 9.5L9.3 8.6Z", True)],
    "people": [("M9 11.5A3.5 3.5 0 1 0 9 4.5A3.5 3.5 0 1 0 9 11.5Z", True), ("M2.5 20C3 16.5 5.7 14.5 9 14.5S15 16.5 15.5 20Z", True),
               ("M16 4.8A3.2 3.2 0 0 1 16 11.2", False), ("M18 14.8C20 15.6 21.2 17.4 21.5 20", False)],
    "cart": [("M2.5 4H5.5L8 15.5H18.5L20.8 7.5H6.6", False), ("M9.5 21A1.6 1.6 0 1 0 9.5 17.8A1.6 1.6 0 1 0 9.5 21Z", "ink"),
             ("M17 21A1.6 1.6 0 1 0 17 17.8A1.6 1.6 0 1 0 17 21Z", "ink"), ("M7.2 11.5H19.6", False)],
    "spark": [("M11 3L13 10L20 12L13 14L11 21L9 14L2 12L9 10Z", True), ("M19 2.5L19.8 4.7L22 5.5L19.8 6.3L19 8.5L18.2 6.3L16 5.5L18.2 4.7Z", "ink")],
    "play": [("M3 6A2 2 0 0 1 5 4H19A2 2 0 0 1 21 6V15A2 2 0 0 1 19 17H5A2 2 0 0 1 3 15Z", True), ("M10 7.5L15 10.5L10 13.5Z", "ink"),
             ("M12 17V20.5", False), ("M7.5 20.5H16.5", False)],
    "window": [("M3 6A2 2 0 0 1 5 4H19A2 2 0 0 1 21 6V18A2 2 0 0 1 19 20H5A2 2 0 0 1 3 18Z", True), ("M3 8.5H21", False),
               ("M7 13H14", False), ("M7 16H11", False)],
    "globe": [("M12 21A9 9 0 1 0 12 3A9 9 0 1 0 12 21Z", True), ("M3 12H21", False),
              ("M12 3C9.5 5.5 8.5 8.7 8.5 12S9.5 18.5 12 21C14.5 18.5 15.5 15.3 15.5 12S14.5 5.5 12 3Z", False)],
    "mail": [("M4 5H20A1.5 1.5 0 0 1 21.5 6.5V17.5A1.5 1.5 0 0 1 20 19H4A1.5 1.5 0 0 1 2.5 17.5V6.5A1.5 1.5 0 0 1 4 5Z", True),
             ("M3 6.5L12 13L21 6.5", False)],
    "pen": [("M15.5 4L20 8.5L9 19.5H4.5V15Z", True), ("M13 6.5L17.5 11", False)],
}


def icon(s, kind, x, y, size, fill="pop"):
    k = size / 24
    paths = "".join(f'<path d="{d}" fill="{s.col(fill) if f is True else s.col("ink") if f == "ink" else "none"}"/>'
                    for d, f in ICONS[kind])
    s.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.3f})" stroke="{s.col("ink")}" stroke-width="{1.9 / k:.2f}" '
          f'stroke-linecap="round" stroke-linejoin="round">{paths}</g>')


def arrow_button(s, x, y, size=30):
    """The pop square with an up-right arrow: the one loud colour on a card."""
    s.rect(x + 2, y + 2, size, size, "ink", 8)
    s.rect(x, y, size, size, "pop", 8, "ink", 2)
    m, e = size * 0.31, size * 0.69
    s.add(f'<path d="M{x + m:.1f} {y + e:.1f} L{x + e:.1f} {y + m:.1f} M{x + m + 2:.1f} {y + m:.1f} H{x + e:.1f} V{y + e - 2:.1f}" '
          f'stroke="{s.col("on-pop")}" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


# ----------------------------------------------------------------------------- hero
def monogram(s, x, y, size, letter):
    """The S mark: a cream tile on a pop shadow, the same colours in both themes."""
    L = TOKENS["light"]
    off = size * 0.08
    s.rect(x + off, y + off, size, size, L["pop"], size * 0.2)
    s.rect(x, y, size, size, L["bg"], size * 0.2, L["ink"], max(2, size * 0.05))
    s.text(x + size / 2, y + size * 0.77, letter, "d700", size * 0.76, L["ink"], "middle")


def sticker_link(s, x, y, label, size, rot=5):
    w, h = text_width(label, "d700", size) + size * 1.6, size * 2.15
    with s.rotated(rot, x + w / 2, y + h / 2):
        s.rect(x + 4, y + 4, w, h, "ink", 10)
        s.rect(x, y, w, h, "pop", 10, "ink", 2)
        s.text(x + w / 2, y + h / 2 + size * 0.36, label, "d700", size, "on-pop", "middle")
    return w


def name_highlight(s, x, base, size, name):
    """Draws the name on a rose highlight; returns its width."""
    w = text_width(name, "d700", size)
    s.rect(x - size * 0.14, base - size * 0.93, w + size * 0.28, size * 1.2, "rose", size * 0.2)
    s.text(x, base, name, "d700", size)
    return w


def hero_label(P):
    return f"Hi, I'm {P['name']}. {P['tagline']}"


def flow_chips(s, items, x0, y0, maxx, font, size, h, pad, gap_x, gap_y, draw=True, shadow=3):
    """Lays chips left to right, wrapping at maxx. Returns the bottom y."""
    x, y = x0, y0
    for label, fill in items:
        w = text_width(label, font, size) + pad * 2
        if x > x0 and x + w > maxx:
            x, y = x0, y + h + gap_y
        if draw:
            s.chip(x, y, label, fill, font, size, h, pad, 9, shadow, sw=2)
        x += w + gap_x
    return y + h


def hero(t, P):
    x0, maxx = 172, 846
    tag_size = 20
    tag_lines = wrap(P["tagline"], "d500", tag_size, maxx - x0)
    chips_y = 150 + (len(tag_lines) - 1) * 27 + 22
    dummy = Svg(880, 10, t, "")
    bottom = flow_chips(dummy, P["tags"], x0, chips_y, maxx, "d600", 15, 32, 13, 14, 12, draw=False)
    s = Svg(880, int(bottom + 42), t, hero_label(P))
    s.board()
    monogram(s, 40, 42, 104, P["monogram"])
    sw = text_width(P["sticker"]["label"], "d700", 20) + 32
    size = fit("Hi, I'm " + P["name"], "d700", 58, 880 - 40 - sw - 24 - x0, 40)
    hi = s.text(x0, 106, "Hi, I'm ", "d700", size)
    name_highlight(s, x0 + hi, 106, size, P["name"])
    for k, line in enumerate(tag_lines):
        s.text(x0, 150 + k * 27, line, "d500", tag_size, "muted")
    flow_chips(s, P["tags"], x0, chips_y, maxx, "d600", 15, 32, 13, 14, 12)
    sticker_link(s, 880 - 34 - sw, 34, P["sticker"]["label"], 20)
    return s


def hero_phone(t, P):
    tag_lines = wrap(P["tagline"], "d500", 20, 388)
    chips_y = 152 + 27 * len(tag_lines)
    dummy = Svg(440, 10, t, "")
    bottom = flow_chips(dummy, P["tags"], 26, chips_y, 414, "d600", 15, 32, 13, 12, 12, draw=False)
    s = Svg(440, int(bottom + 30), t, hero_label(P))
    s.board()
    monogram(s, 26, 30, 80, P["monogram"])
    s.text(124, 64, "Hi, I'm", "d700", 30)
    size = fit(P["name"], "d700", 46, 414 - 124 - 8, 32)
    name_highlight(s, 128, 116, size, P["name"])
    sticker_link(s, 414 - text_width(P["sticker"]["label"], "d700", 16) - 26, 22, P["sticker"]["label"], 16)
    for k, line in enumerate(tag_lines):
        s.text(26, 160 + k * 27, line, "d500", 20, "muted")
    flow_chips(s, P["tags"], 26, chips_y, 414, "d600", 15, 32, 13, 12, 12)
    return s


# ----------------------------------------------------------------------------- link badges
def badge(t, link):
    label, handle, ic = link["label"], link["handle"], link["icon"]
    w = 28 + (30 if ic else 0) + text_width(label, "d600", 17) + (12 + text_width(handle, "m400", 15) if handle else 0)
    s = Svg(int(w) + 8, 46, t, f"{label} {handle}".strip())
    s.rect(4, 7, w - 4, 36, "ink", 10)
    s.rect(1, 3, w - 4, 36, link["fill"], 10, "ink", 2)
    x = 15
    if ic:
        icon(s, ic, x - 1, 9, 24, "card" if link["fill"] != "card" else "blue")
        x += 30
    x += s.text(x, 27, label, "d600", 17) + 12
    if handle:
        s.text(x, 26, handle, "m400", 15)
    return s


# ----------------------------------------------------------------------------- section labels
def label(t, title, chip, fill):
    s = Svg(880, 66, t, title)
    w = text_width(title, "d700", 28) + 36
    with s.rotated(-1.2, 12 + w / 2, 33):
        s.rect(16, 14, w, 44, "ink", 12)
        s.rect(12, 10, w, 44, fill, 12, "ink", 2)
        s.text(30, 42, title, "d700", 28)
    if chip:
        s.chip(w + 36, 20, chip, "card", "m500", 15, 30, 11)
    return s


def label_phone(t, title, fill):
    s = Svg(440, 80, t, title)
    w = text_width(title, "d700", 38) + 40
    with s.rotated(-1.2, 12 + w / 2, 40):
        s.rect(16, 16, w, 54, "ink", 14)
        s.rect(12, 12, w, 54, fill, 14, "ink", 2)
        s.text(32, 52, title, "d700", 38)
    return s


# ----------------------------------------------------------------------------- whoami terminal
def whoami_lines(P, today, phone=False):
    years = years_since(P["career_start"], today)
    me = P["terminal_title"].split("@")[0]
    who = ([[(me, "on-screen", "m500"), (f"  ·  {P['role']}", "on-screen-muted", None)],
            [(P["location"], "on-screen-muted", None)]] if phone else
           [[(me, "on-screen", "m500"), (f"  ·  {P['role']}  ·  {P['location']}", "on-screen-muted", None)]])
    L = [[("$ ", "pop", "m500"), ("whoami", "on-screen", "m500")], *who,
         [(P["whoami"].format(years=years), "on-screen-muted", None)], None,
         [("$ ", "pop", "m500"), ("cat experience.txt", "on-screen", "m500")]]
    L += [[("→ ", "go", None), (when, "on-screen", "m500"), (what, "on-screen-muted", None)] for when, what in P["experience"]]
    L += [None, [("$ ", "pop", "m500"), ("cat highlights.txt", "on-screen", "m500")]]
    L += [[("→ ", "go", None), (h, "on-screen-muted", None)] for h in P["highlights"]]
    L += [[("$ ", "pop", "m500")]]
    return L


def whoami_label(P, today):
    years = years_since(P["career_start"], today)
    exp = "; ".join(f"{w.strip()}: {x}" for w, x in P["experience"])
    return (f"whoami: {P['full_name']}, {P['role']}, {P['location']}. {P['whoami'].format(years=years)} "
            f"Experience: {exp}. Highlights: {'; '.join(P['highlights'])}.")


def terminal_rows(lines, size, maxw):
    """Wraps each line to maxw; the last run wraps with a hanging indent under itself."""
    rows = []
    for line in lines:
        if line is None:
            rows.append(None)
            continue
        whole = "".join(t for t, _, _ in line)
        if text_width(whole, "m400", size) <= maxw:
            rows.append(line)
            continue
        *head, (last, fill, font) = line
        indent = "".join(t for t, _, _ in head)
        parts = wrap(last, "m400", size, maxw - text_width(indent, "m400", size))
        rows.append([*head, (parts[0], fill, font)])
        rows += [[(NBSP * len(indent), fill, None), (p, fill, font)] for p in parts[1:]]
    return rows


def terminal(s, x, y, w, title, lines, size, lh, pad):
    rows = terminal_rows(lines, size, w - pad * 2)
    h = 38 + pad + sum(lh * 0.45 if r is None else lh for r in rows) - lh * 0.3 + pad * 0.6
    s.rect(x + 4, y + 4, w, h, "ink", 14)
    s.rect(x, y, w, h, "screen", 14, "ink", 2)
    s.add(f'<line x1="{x}" y1="{y + 38}" x2="{x + w}" y2="{y + 38}" stroke="{s.col("ink")}" stroke-width="2"/>')
    for i, c in enumerate(("pop", "amber", "go")):
        s.add(f'<circle cx="{x + 22 + i * 20}" cy="{y + 19}" r="6" fill="{TOKENS["dark"][c] if c == "amber" else s.col(c)}" '
              f'stroke="{s.col("ink")}" stroke-width="1.5"/>')
    s.text(x + w / 2, y + 25, title, "m400", 15, "on-screen-muted", "middle")
    ly = y + 38 + pad + size * 0.7
    for row in rows:
        if row is None:
            ly += lh * 0.45
            continue
        s.runs(x + pad, ly, row, size)
        ly += lh
    cx = x + pad + text_width("$ ", "m500", size)
    s.rect(cx, ly - lh - size * 0.82, size * 0.56, size * 1.05, "on-screen", 1, extra='class="cursor"')
    s.css.add("@keyframes blink{50%{opacity:0}}.cursor{animation:blink 1.1s steps(1) infinite}"
              "@media (prefers-reduced-motion:reduce){.cursor{animation:none}}")
    return h


def whoami(t, P, today, phone=False):
    W, x, w, size, lh, pad = (440, 14, 408, 16, 26, 18) if phone else (880, 24, 826, 18, 29, 24)
    lines = whoami_lines(P, today, phone)
    probe = Svg(W, 10, t, "")
    h = terminal(probe, x, 0, w, P["terminal_title"], lines, size, lh, pad)
    s = Svg(W, int(h + 44), t, whoami_label(P, today))
    s.board()
    terminal(s, x, 20, w, P["terminal_title"], lines, size, lh, pad)
    return s


# ----------------------------------------------------------------------------- project cards
def project_label(p):
    return f"{p['name']}: {p['line']} {p['status'].capitalize()}. {p['fact']}."


def icon_tile(s, x, y, size, p):
    s.rect(x + 3, y + 3, size, size, "ink", size * 0.22)
    s.rect(x, y, size, size, p["tint"], size * 0.22, "ink", 2)
    icon(s, p["icon"], x + size * 0.18, y + size * 0.18, size * 0.64, "card")


def status_pill(s, x, y, p, size, h, pad):
    return s.chip(x, y, p["status"], "go" if p["live"] else "card", "m500", size, h, pad, h / 2,
                  tcol="on-go" if p["live"] else "text")


def project(t, p):
    s = Svg(440, 304, t, project_label(p))
    s.board(outline=False)
    x, y, w, h = 16, 16, 408, 274
    s.card(x, y, w, h, p["tint"] if t == "dark" else "card")
    if t == "light":   # a soft wash of the tint in light mode, as a pastel card
        s.rect(x + 1, y + 1, w - 2, h - 2, p["tint"], 17, extra='opacity="0.55"')
    icon_tile(s, x + 20, y + 22, 72, p)
    nx = x + 110
    size = fit(p["name"], "d700", 28, w - 110 - 56, 22)
    s.text(nx, y + 58, p["name"], "d700", size)
    status_pill(s, nx, y + 70, p, 13, 24, 10)
    arrow_button(s, x + w - 46, y + 14, 28)
    lines = wrap(p["line"], "d500", 19, w - 40)
    if len(lines) > 2:
        raise ValueError(f"{p['name']}: the line needs {len(lines)} rows; shorten it to two")
    for k, line in enumerate(lines):
        s.text(x + 20, y + 134 + k * 26, line, "d500", 19)
    cx = x + 20
    for lab, fill in p["chips"]:
        cx += s.chip(cx, y + 186, lab, fill, "m500", 13, 26, 9) + 8
    s.text(x + 20, y + 246, p["fact"], "m400", fit(p["fact"], "m400", 15, w - 40, 12), "muted")
    return s


def project_phone(t, p):
    """Same 440 viewBox, shown at 49%: icon, name and status only, all big."""
    s = Svg(440, 250, t, project_label(p))
    s.board(outline=False)
    x, y, w, h = 16, 16, 408, 218
    s.card(x, y, w, h, p["tint"] if t == "dark" else "card")
    if t == "light":
        s.rect(x + 1, y + 1, w - 2, h - 2, p["tint"], 17, extra='opacity="0.55"')
    icon_tile(s, x + 22, y + 24, 84, p)
    nx, avail = x + 22 + 84 + 18, w - 22 - 84 - 18 - 16
    size = 46
    lines = wrap(p["name"], "d700", size, avail)
    while size > 34 and (len(lines) > 2 or max(text_width(l, "d700", size) for l in lines) > avail):
        size -= 1
        lines = wrap(p["name"], "d700", size, avail)
    lh = size + 2
    top = y + 24 + (84 - len(lines) * lh) / 2 + size * 0.8
    for k, line in enumerate(lines):
        s.text(nx, top + k * lh, line, "d700", size)
    ps = fit(p["status"], "m500", 30, w - 44 - 28, 22)
    status_pill(s, x + 22, y + 132, p, ps, ps + 16, 14)
    return s


# ----------------------------------------------------------------------------- article tiles
def article_label(a):
    return f"{a['title']}, on {a['site']}, {long_date(a['date'])}"


def article_cover(s, x, y, w, h, a, site_size):
    """The drawn cover: the tint, a tilted page of text bars, the site's name."""
    s.rect(x, y, w, h, a["tint"], 10, "ink", 2)
    px, py, pw, ph = x + w - 112, y + 20, 86, 100
    with s.rotated(6, px + pw / 2, py + ph / 2):
        s.rect(px + 3, py + 3, pw, ph, "ink", 8)
        s.rect(px, py, pw, ph, "card", 8, "ink", 2)
        s.rect(px + 12, py + 14, pw - 30, 9, "pop", 4)
        for k, frac in enumerate((0.8, 0.66, 0.74, 0.5, 0.7)):
            s.rect(px + 12, py + 34 + k * 12, (pw - 24) * frac, 5, "muted", 2.5, extra='opacity="0.45"')
    icon(s, "pen", x + 16, y + 16, 30, "card")
    s.text(x + 16, y + h - 18, a["site"], "d700", site_size)


def ellipsize(lines, keep, font, size, maxw):
    if len(lines) <= keep:
        return lines
    lines = lines[:keep]
    while text_width(lines[-1] + "…", font, size) > maxw and " " in lines[-1]:
        lines[-1] = lines[-1].rsplit(" ", 1)[0]
    lines[-1] = lines[-1].rstrip(",:;") + "…"
    return lines


def article(t, a):
    s = Svg(292, 300, t, article_label(a))
    s.board(outline=False)
    x, y, w, h = 14, 14, 264, 272
    s.card(x, y, w, h, "card", 16)
    article_cover(s, x + 12, y + 12, w - 24, 135, a, 22)
    lines = ellipsize(wrap(a["title"], "d600", 18, w - 24), 3, "d600", 18, w - 24)
    for k, line in enumerate(lines):
        s.text(x + 12, y + 174 + k * 23, line, "d600", 18)
    s.text(x + 12, y + h - 16, f"{long_date(a['date'])}  ·  {a['site']}", "m400", 13, "muted")
    return s


def article_phone(t, a):
    s = Svg(292, 286, t, article_label(a))
    s.board(outline=False)
    x, y, w, h = 14, 14, 264, 258
    s.card(x, y, w, h, "card", 16)
    article_cover(s, x + 12, y + 12, w - 24, 135, a, 30)
    lines = ellipsize(wrap(a["title"], "d600", 28, w - 24), 2, "d600", 28, w - 24)
    for k, line in enumerate(lines):
        s.text(x + 12, y + 186 + k * 34, line, "d600", 28)
    return s


# ----------------------------------------------------------------------------- tech stack board
def stack_label(P):
    return "Tech stack. " + " ".join(f"{name}: {', '.join(items)}." for name, _, items in P["stack"])


def _stack_layout(P, W, lab_w, size, h, gap, lsize, inline):
    """[(row y, label, fill, label width, [(x, y, item)])] and the bottom y. Desktop keeps the labels in a column;
    inline (the phone) sizes each label to its text and lets the chips flow on after it, wrapping to the left edge."""
    rows, y = [], 26
    for name, fill, items in P["stack"]:
        lw = text_width(name, "d700", lsize) + 24 if inline else lab_w
        first = 26 + lw + (12 if inline else 16)
        x0 = 26 if inline else first
        x, yy, placed = first, y, []
        for item in items:
            w = text_width(item, "m500", size) + 22
            if x > x0 and x + w > W - 26:
                x, yy = x0, yy + h + 10
            placed.append((x, yy, item))
            x += w + gap
        rows.append((y, name, fill, lw, placed))
        y = yy + h + (16 if not inline else 18)
    return rows, y


def stack(t, P, phone=False):
    W, lab_w, size, h, lsize = (440, 0, 15, 32, 17) if phone else (880, 134, 14, 30, 17)
    rows, bottom = _stack_layout(P, W, lab_w, size, h, 10, lsize, inline=phone)
    s = Svg(W, int(bottom + 12), t, stack_label(P))
    s.board()
    for k, (y, name, fill, lw, placed) in enumerate(rows):
        with s.rotated(-1 if k % 2 else 1, 26 + lw / 2, y + h / 2):
            s.rect(29, y + 3, lw, h, "ink", 9)
            s.rect(26, y, lw, h, fill, 9, "ink", 2)
            s.text(26 + 12, y + h / 2 + lsize * 0.36, name, "d700", lsize)
        for x, yy, item in placed:
            s.chip(x, yy, item, "card", "m500", size, h, 11, 8, 2)
    return s
