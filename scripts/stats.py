# The "On GitHub" board (sticker counters) and the contribution graphs: the last 12 months on show, and one
# graph per calendar year for the README's <details>. A cell prints its count when the day has any; empty
# days stay quiet, which reads better than a field of zeros. Every total is the sum of the cells drawn.
from datetime import date, timedelta
from math import ceil

from cards import icon
from svgkit import TOKENS, Svg, mix, text_width, wrap


def fmt(n):
    return f"{n:,}"


def short_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')}"


def long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def plural(n, word):
    return f"{fmt(n)} {word}{'' if n == 1 else 's'}"


def accounts_text(P):
    return " + ".join(f"@{a}" for a in P["accounts"])


# ----------------------------------------------------------------------------- the board
FILLS = ["blue", "green", "amber", "violet", "teal", "rose", "green"]
ROTS = [-1.2, 1, -0.8, 1.2, -0.7, 0.6, -0.7]
ICON_OF = ["calendar", "flame", "trophy", "chart", "folder", "star", "people"]


def counters(data):
    c, r = data["contrib"], data["repos"]
    cur, best = c["current_streak"], c["longest_streak"]
    streak_note = f"current streak, since {short_date(cur['start'])}" if cur["days"] else "no streak right now"
    best_note = f"longest streak, {date.fromisoformat(best['start']).strftime('%b %Y')}" if best["days"] else "longest streak"
    return [
        (fmt(c["last_year"]), "contributions in the last year"),
        (plural(cur["days"], "day"), streak_note),
        (plural(best["days"], "day"), best_note),
        (fmt(c["all_time"]), f"contributions since {c['since_year']}"),
        (fmt(r["repos"]), "public repos"),
        (fmt(r["stars"]), "stars earned"),
        (fmt(r["followers"]), "followers"),
    ]


def board_label(data, P):
    parts = [f"{n} {l}" for n, l in counters(data)]
    who = f" (accounts {accounts_text(P)} together)" if len(P["accounts"]) > 1 else ""
    return f"On GitHub{who}: " + ", ".join(parts) + "."


def sticker(s, x, y, w, h, fill, rot):
    s.add(f'<g transform="rotate({rot} {x + w / 2:.1f} {y + h / 2:.1f})">')
    s.rect(x + 4, y + 4, w, h, "ink", 18)
    s.rect(x, y, w, h, fill, 18, "ink", 2)


def github_board(t, data, P):
    cs = counters(data)
    s = Svg(880, 340, t, board_label(data, P))
    s.board()
    tw = s.text(32, 54, "On GitHub", "d700", 30)
    if len(P["accounts"]) > 1:
        s.chip(32 + tw + 14, 31, accounts_text(P), "card", "m500", 13, 26, 9)
    s.text(848, 52, f"redrawn every night · {long_date(data['today'])}", "m400", 15, "muted", "end")
    for i in range(4):
        x, y = 32 + i * 208, 80
        sticker(s, x, y, 190, 136, FILLS[i], ROTS[i])
        icon(s, ICON_OF[i], x + 190 - 44, y + 10, 30)
        num, lab = cs[i]
        s.text(x + 16, y + 70, num, "d700", 40 if text_width(num, "d700", 40) < 158 else 34)
        for k, line in enumerate(wrap(lab, "m400", 15, 160)[:3]):
            s.text(x + 16, y + 94 + k * 19, line, "m400", 15)
        s.add("</g>")
    for j in range(3):
        x, w, y = (32, 306, 580)[j], 258, 238
        sticker(s, x, y, w, 66, FILLS[4 + j], ROTS[4 + j])
        icon(s, ICON_OF[4 + j], x + 16, y + 17, 32)
        num, lab = cs[4 + j]
        nw = s.text(x + 60, y + 45, num, "d700", 34)
        s.text(x + 60 + nw + 10, y + 41, lab, "m400", 15)
        s.add("</g>")
    return s


def github_board_phone(t, data, P):
    cs = counters(data)
    multi = len(P["accounts"]) > 1
    top = 110 if multi else 78
    s = Svg(440, top + 112 + 3 * 106 + 12, t, board_label(data, P))
    s.board()
    s.text(26, 54, "On GitHub", "d700", 30)
    s.text(414, 52, "redrawn nightly", "m400", 15, "muted", "end")
    if multi:
        s.chip(26, 68, accounts_text(P), "card", "m500", 14, 28, 10)
    sticker(s, 26, top, 388, 100, FILLS[0], ROTS[0])
    nw = s.text(44, top + 64, cs[0][0], "d700", 50)
    icon(s, ICON_OF[0], 26 + 388 - 46, top + 12, 32)
    for k, line in enumerate(wrap(cs[0][1], "m400", 16, 388 - 44 - nw - 16 - 40)[:3]):
        s.text(44 + nw + 16, top + 44 + k * 20, line, "m400", 16)
    s.add("</g>")
    for k in range(1, 7):
        col, row = (k - 1) % 2, (k - 1) // 2
        x, y = 26 + col * 200, top + 120 + row * 106
        sticker(s, x, y, 188, 92, FILLS[k], ROTS[k])
        icon(s, ICON_OF[k], x + 188 - 36, y + 8, 24)
        num = cs[k][0]
        s.text(x + 14, y + 42, num, "d700", 34 if text_width(num, "d700", 34) < 130 else 28)
        for m, line in enumerate(wrap(cs[k][1], "m400", 15, 160)[:2]):
            s.text(x + 14, y + 64 + m * 18, line, "m400", 15)
        s.add("</g>")
    return s


# ----------------------------------------------------------------------------- contribution graphs
def sunday_of(d):
    return d - timedelta(days=(d.weekday() + 1) % 7)


def level_colors(s):
    base = s.col("card")
    empty = mix(s.col("muted"), base, 0.14)
    green, go = s.col("green"), s.col("go")
    return [empty, mix(go, green, 0.15), mix(go, green, 0.45), mix(go, green, 0.75), go]


def level_of(n, top):
    return 0 if n <= 0 or top <= 0 else min(4, max(1, ceil(4 * n / top)))


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ink_on(fill):
    inks = (TOKENS["light"]["ink"], "#ffffff")
    return max(inks, key=lambda c: (max(_lum(c), _lum(fill)) + 0.05) / (min(_lum(c), _lum(fill)) + 0.05))


class Layout:
    def __init__(self, W, rows, pitch, cell, label, head, num):
        self.W, self.rows, self.pitch, self.cell, self.label, self.head, self.num = W, rows, pitch, cell, label, head, num


DESKTOP = Layout(880, 2, 29, 26, 15, 24, 12)     # two half-year rows of 27 weeks
PHONE = Layout(440, 4, 25.2, 23, 15, 26, 11)     # four quarter rows of 14 weeks


def graph(t, L, days, start, end, words, note):
    cells, d = [], start
    while d <= end:
        cells.append((d, days.get(d.isoformat(), 0)))
        d += timedelta(days=1)
    total = sum(n for _, n in cells)
    title = f"{plural(total, 'contribution')} {words}"
    top = max(n for _, n in cells)
    base = sunday_of(start)
    ncols = (end - base).days // 7 + 1
    per = ceil(ncols / L.rows)
    block = L.label + 8 + 7 * L.pitch
    phone = L.W == 440
    head_h = L.head + (24 if phone else 0)
    cx, cw = (26, 388) if phone else (28, 824)
    inner = 16 + head_h + 16 + L.rows * block + (L.rows - 1) * 14 + 14 + 24 + 10
    s = Svg(L.W, int(inner + 56), t, title)
    s.board()
    y0 = 28
    s.rect(cx + 4, y0 + 4, cw, inner, "ink", 16)
    s.rect(cx, y0, cw, inner, "card", 16, "ink", 2)
    nw = s.text(cx + 16, y0 + 16 + L.head, fmt(total), "d700", L.head)
    rest = title[len(fmt(total)) + 1:]
    if phone:
        s.text(cx + 16, y0 + 16 + L.head + 24, rest, "m400", 16)
    else:
        s.text(cx + 16 + nw + 9, y0 + 16 + L.head, rest, "m400", 17)
    lv = level_colors(s)
    gx = cx + 16
    by = y0 + 16 + head_h + 16
    for r in range(L.rows):
        c0, c1 = r * per, min(ncols, (r + 1) * per)
        last_label_end, prev_month = -99, None
        for col in range(c0, c1):
            mid = min(max(base + timedelta(days=7 * col + 3), start), end)
            lx = gx + (col - c0) * L.pitch
            if mid.month != prev_month and lx > last_label_end + 6:
                s.text(lx, by + L.label, mid.strftime("%b"), "m400", L.label, "muted")
                last_label_end, prev_month = lx + text_width("Mar", "m400", L.label), mid.month
        rects, nums = [], []
        for d, n in cells:
            col, row = (d - base).days // 7, (d.weekday() + 1) % 7
            if not c0 <= col < c1:
                continue
            x, y = gx + (col - c0) * L.pitch, by + L.label + 8 + row * L.pitch
            fill = lv[level_of(n, top)]
            rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{L.cell}" height="{L.cell}" rx="5" fill="{fill}"/>')
            if n > 0:
                txt = f"{n / 1000:.1f}k" if n >= 1000 else str(n)
                size = L.num
                while text_width(txt, "m500", size) > L.cell - 3 and size > 7:
                    size -= 0.5
                nums.append((x + L.cell / 2, y + L.cell / 2 + size * 0.35, txt, size, ink_on(fill)))
        s.add("".join(rects))
        for x, y, txt, size, ink in nums:
            s.text(x, y, txt, "m500", size, ink, "middle")
        by += block + 14
    ly = by - 14 + 14 + 16
    lw = text_width("Less", "m400", 15) + 8 + 5 * 18 + 5 + text_width("More", "m400", 15)
    lx = cx + cw - 16 - lw
    lx += s.text(lx, ly, "Less", "m400", 15, "muted") + 8
    for k in range(5):
        s.rect(lx + k * 18, ly - 13, 15, 15, lv[k], 3)
    s.text(lx + 5 * 18 + 5, ly, "More", "m400", 15, "muted")
    s.text(cx + 16, ly, note, "m400", 15, "muted")
    return s, total, title


def graph_specs(data):
    """[(key, summary or None, start, end, words)]: the last 12 months, then each year, newest first."""
    today = date.fromisoformat(data["today"])
    first = sunday_of(today - timedelta(days=364))
    specs = [("12m", None, first, today, "in the last 12 months")]
    for y in range(today.year, data["contrib"]["since_year"] - 1, -1):
        specs.append((str(y), str(y), date(y, 1, 1), min(date(y, 12, 31), today), f"in {y}"))
    return specs


def make_graphs(t, data, P):
    """({asset name: Svg}, [(key, summary, total, title)])."""
    days = data["contrib"]["days"]
    note = accounts_text(P) if len(P["accounts"]) > 1 else "contributions per day"
    svgs, info = {}, []
    for key, summary, start, end, words in graph_specs(data):
        s, total, title = graph(t, DESKTOP, days, start, end, words, note)
        svgs[f"graph-{key}-{t}.svg"] = s
        svgs[f"graph-{key}-phone-{t}.svg"] = graph(t, PHONE, days, start, end, words, "per day")[0]
        info.append((key, summary, total, title))
    return svgs, info
