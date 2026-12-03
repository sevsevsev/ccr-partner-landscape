"""SY26-27 CCR Partner Landscape: a meeting dashboard, one message per screen, fed by the shared Google Sheet."""
from __future__ import annotations

import datetime as dt
import math
from zoneinfo import ZoneInfo
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ccr_data as D

# Design tokens from the SDP Strategic Partnerships Dashboard Design System.
INK = "#0b315b"
INK_MUTED = "#4a5568"
ACCENT = "#006995"
LINE = "#d9dde3"
SURFACE = "#ffffff"
SURFACE_SUBTLE = "#f5f6f8"
CHART_1 = INK
CHART_CONTEXT = "#aab2c0"
WATCH = "#ffaa30"
WATCH_INK = "#8a5a00"
WATCH_TINT = "#fff4e0"
NOTE_TINT = "#e8f2f7"
FONT = "Arial, Helvetica, sans-serif"

SIZE_PX = {1: 12, 2: 17, 3: 23, 4: 29}
GRADE_NAMES = {"g9": "9th", "g10": "10th", "g11": "11th", "g12": "12th"}
TTL_SECONDS = 600
NUDGE_PX = 20
WATCH_STYLE = f"background-color: {WATCH_TINT}; color: {WATCH_INK}; font-weight: 700"
LOGO = Path(__file__).parent / "assets" / "office-of-strategic-partnerships-color.png"

st.set_page_config(page_title="SY26-27 CCR Partner Landscape", page_icon="🏫", layout="wide", initial_sidebar_state="auto")

CSS = f"""
<style>
html, body, [class*="st-"], .stApp, p, div, span, td, th, input, button, label {{ font-family: {FONT} !important; }}
[data-testid="stIconMaterial"], .material-symbols-rounded, span[class*="material-symbols"] {{ font-family: "Material Symbols Rounded" !important; }}
.stApp {{ color: {INK}; }}
.sdp-title {{ font-size: 24px !important; line-height: 30px; font-weight: 700; color: {INK}; margin: 0 0 8px 0; }}
.sdp-heading {{ font-size: 16px !important; line-height: 22px; font-weight: 700; color: {INK}; margin: 0 0 8px 0; }}
.sdp-body {{ font-size: 14px !important; line-height: 20px; color: {INK}; margin: 0 0 8px 0; }}
.sdp-label {{ font-size: 12px !important; line-height: 16px; color: {INK_MUTED}; margin: 0 0 16px 0; }}
.sdp-metric {{ font-size: 38px !important; line-height: 42px; font-weight: 700; color: {INK}; margin: 0; }}
.sdp-metric small {{ font-size: 18px !important; font-weight: 400; color: {INK_MUTED}; }}
.sdp-kpi {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 8px; padding: 14px 16px 12px 16px; margin: 4px 0 20px 0; min-height: 112px; }}
.sdp-kpi .sdp-label {{ font-size: 14px !important; line-height: 18px; margin: 6px 0 0 0; }}
.sdp-chip {{ display: inline-block; background: {WATCH_TINT}; color: {WATCH_INK}; font-weight: 700; font-size: 12px; line-height: 16px; padding: 1px 8px; border-radius: 2px; margin-left: 6px; }}
.sdp-note {{ background: {NOTE_TINT}; border-radius: 8px; padding: 8px 12px; font-size: 14px; line-height: 20px; color: {INK}; margin: 0 0 16px 0; }}
.sdp-watch {{ background: {WATCH_TINT}; border-radius: 8px; padding: 8px 12px; font-size: 14px; line-height: 20px; color: {INK}; margin: 0 0 16px 0; }}
.sdp-watch b {{ color: {WATCH_INK}; }}
.sdp-reflect {{ background: {NOTE_TINT}; border-left: 4px solid {ACCENT}; border-radius: 8px; padding: 12px 16px; margin: 0 0 20px 0; font-size: 16px; line-height: 22px; font-weight: 700; color: {INK}; }}
.sdp-findings {{ margin: 0 0 12px 0; padding-left: 20px; font-size: 14px !important; line-height: 20px; color: {INK}; }}
.sdp-findings li {{ margin-bottom: 6px; }}
.sdp-findings b {{ font-weight: 700; }}
.sdp-measure {{ background: {SURFACE_SUBTLE}; border: 1px solid {LINE}; border-radius: 8px; padding: 12px 14px; margin: 0 0 14px 0; font-size: 14px; line-height: 20px; color: {INK}; }}
.sdp-measure .q {{ font-weight: 700; }}
.sdp-measure .opts {{ margin: 4px 0 0 0; padding-left: 20px; }}
.sdp-measure .src {{ font-size: 12px !important; line-height: 16px; color: {INK_MUTED}; margin-top: 8px; }}
.sdp-scroll {{ overflow-y: auto; border: 1px solid {LINE}; border-radius: 8px; margin-bottom: 8px; }}
table.sdp-table {{ border-collapse: collapse; width: 100%; font-size: 14px !important; line-height: 18px; color: {INK}; }}
table.sdp-table th {{ position: sticky; top: 0; background: {SURFACE_SUBTLE}; color: {INK_MUTED}; font-weight: 400; font-size: 12px; line-height: 16px; text-align: left; padding: 8px 12px; border-bottom: 1px solid {LINE}; white-space: normal; vertical-align: bottom; }}
table.sdp-table td {{ padding: 8px 12px; border-bottom: 1px solid {LINE}; vertical-align: middle; }}
table.sdp-table th.num, table.sdp-table td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.sdp-table tr.watch td {{ background: {WATCH_TINT}; }}
table.sdp-table td.flag {{ color: {WATCH_INK}; font-weight: 700; }}
table.sdp-table td.watchcell {{ background: {WATCH_TINT}; color: {WATCH_INK}; font-weight: 700; }}
table.sdp-table .bar {{ display: inline-block; height: 10px; background: {CHART_CONTEXT}; border-radius: 2px; vertical-align: middle; margin-right: 6px; }}
table.sdp-table td.muted {{ color: {INK_MUTED}; }}
    table.sdp-table td.total {{ font-weight: 700; }}
    table.sdp-table tr.total td {{ border-top: 2px solid {LINE}; }}
.sdp-reflect span {{ font-size: 12px !important; line-height: 16px; font-weight: 400; color: {INK_MUTED}; display: block; margin-bottom: 4px; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border-radius: 8px; }}
[data-testid="stVerticalBlockBorderWrapper"] > div {{ border-color: {LINE} !important; border-radius: 8px; }}
[data-testid="stSidebarNav"] a span {{ font-size: 14px; }}
h1, h2, h3 {{ color: {INK}; }}
</style>
"""


# ---------------------------------------------------------------- data

@st.cache_data(ttl=TTL_SECONDS, show_spinner="Reading the Google Sheet…")
def fetch_raw(sheet_id: str) -> tuple[list[dict], list[dict], list[dict], str]:
    raw = tuple(D.fetch_tab(D.TABS[k], sheet_id) for k in ("programs", "enrollment", "issues"))
    return (*raw, dt.datetime.now(ZoneInfo("America/New_York")).strftime("%d %b %Y, %I:%M %p").lstrip("0") + " Eastern")


def get_landscape() -> tuple[D.Landscape, str]:
    try:
        sheet_id = st.secrets.get("sheet_id", D.SHEET_ID)
    except Exception:  # noqa: BLE001 - no secrets file is the normal case
        sheet_id = D.SHEET_ID
    try:
        p, e, i, at = fetch_raw(sheet_id)
    except Exception as exc:  # noqa: BLE001
        st.markdown(CSS, unsafe_allow_html=True)
        st.markdown('<p class="sdp-title">The Google Sheet could not be read</p>', unsafe_allow_html=True)
        st.markdown(f'<p class="sdp-watch"><b>Check</b> that the sheet is shared with "Anyone with the link", then reload this page. '
                    f'Technical details: {exc}</p>', unsafe_allow_html=True)
        if st.button("Try again"):
            fetch_raw.clear()
            st.rerun()
        st.stop()
    return D.build(p, e, i), at


# ---------------------------------------------------------------- helpers

def fmt(n) -> str:
    return "" if n is None else f"{n:,}"


def plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def rows_by_school(L: D.Landscape) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in L.school_programs:
        out.setdefault(r["school"], []).append(r)
    return out


def title(text: str):
    st.markdown(f'<p class="sdp-title">{text}</p>', unsafe_allow_html=True)


def heading(text: str):
    st.markdown(f'<p class="sdp-heading">{text}</p>', unsafe_allow_html=True)


def body(text: str):
    st.markdown(f'<p class="sdp-body">{text}</p>', unsafe_allow_html=True)


def label(text: str):
    st.markdown(f'<p class="sdp-label">{text}</p>', unsafe_allow_html=True)


def rate_text(s: dict) -> str:
    """The school's survey response rate as a whole percentage, or blank."""
    try:
        return f"{float(str(s.get('pses_response_rate')).rstrip('%')):.0f}%" if s.get("pses_response_rate") else ""
    except ValueError:
        return ""


def pses_cell(s: dict) -> str:
    """Table text for the survey measure: a percentage with its tier, or why it is missing."""
    if s.get("pses_tier") is None:
        return "Not surveyed"
    if s["pses_tier"] == "Suppressed":
        return "Missing (low response)"
    return f"{s['pses_pct_all']:.0f}% · {s.get('pses_position') or 'about'} average"


def pses_sentence(s: dict) -> str:
    if s.get("pses_tier") is None:
        return "This school is not in the SY25-26 Philly School Experience Survey enrichment analysis."
    if s["pses_tier"] == "Suppressed":
        return "Students' answers on college and career activities are suppressed for SY25-26 because too few responded."
    n = f"{s['pses_responses']:,} responses" if s.get("pses_responses") else ""
    try:
        rate = f", {float(str(s['pses_response_rate']).rstrip('%')):.0f}% response rate" if s.get("pses_response_rate") else ""
    except ValueError:
        rate = ""
    rng = (f", likely range {s['pses_ci_low']:.0f} to {s['pses_ci_high']:.0f}% from {fmt(s.get('pses_n_item'))} answers on this item"
           if s.get("pses_ci_low") is not None else "")
    pos = s.get("pses_position") or "about"
    verdict = {"below": "below the high school average across the whole likely range",
               "above": "above the high school average across the whole likely range",
               "about": "about the high school average"}[pos]
    return (f"{s['pses_pct_all']:.0f}% of students say all students at this school can learn about jobs, college or training after high school "
            f"(high school average {s['pses_hs_avg']:.0f}%{rng}): {verdict}. {n}{rate}.")


def watch_cells(df, column: str, flagged: set):
    return [WATCH_STYLE if v in flagged else "" for v in df[column]]


def html_table(headers: list, rows: list, max_height: int | None = None):
    """A table whose headers and cells wrap. headers: text or (text, "num"). rows: list of lists of cells, each a string
    or a (text, class) tuple; a row may also be ("__row__", class, cells) to tint the whole row."""
    def esc(t):
        return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    ths = []
    for h in headers:
        text, cls = (h if isinstance(h, tuple) else (h, ""))
        ths.append(f'<th class="{cls}">{esc(text)}</th>')
    trs = []
    for r in rows:
        row_cls, cells = ("", r)
        if isinstance(r, tuple) and r and r[0] == "__row__":
            row_cls, cells = r[1], r[2]
        tds = []
        for i, c in enumerate(cells):
            text, cls = (c if isinstance(c, tuple) else (c, ""))
            if isinstance(headers[i], tuple) and headers[i][1] == "num":
                cls = (cls + " num").strip()
            tds.append(f'<td class="{cls}">{esc(text)}</td>')
        trs.append(f'<tr class="{row_cls}">' + "".join(tds) + "</tr>")
    style = f' style="max-height:{max_height}px"' if max_height else ""
    st.markdown(f'<div class="sdp-scroll"{style}><table class="sdp-table"><thead><tr>' + "".join(ths)
                + "</tr></thead><tbody>" + "".join(trs) + "</tbody></table></div>", unsafe_allow_html=True)


def kpis(items: list[tuple[str, str, str]]):
    """One quiet row of key numbers: (figure, label, watch word or empty). No colour unless a Watch word is given."""
    cols = st.columns(len(items))
    for col, (figure, text, watch) in zip(cols, items):
        chip = f'<span class="sdp-chip">{watch}</span>' if watch else ""
        col.markdown(f'<div class="sdp-kpi"><p class="sdp-metric">{figure}</p><p class="sdp-label">{text}{chip}</p></div>', unsafe_allow_html=True)


def reflect(text: str):
    st.markdown(f'<div class="sdp-reflect"><span>Reflect on this screen</span>{text}</div>', unsafe_allow_html=True)


def chart_layout(fig: go.Figure, **kw):
    fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, color=INK, size=13),
                      hoverlabel=dict(bgcolor=SURFACE, font=dict(family=FONT, color=INK, size=12), bordercolor=LINE), **kw)
    return fig


def selected_point(event) -> str | None:
    try:
        pts = event.selection.points if event and event.selection else []
    except AttributeError:
        pts = event.get("selection", {}).get("points", []) if isinstance(event, dict) else []
    if not pts:
        return None
    picked = pts[0].get("customdata")
    return picked[0] if isinstance(picked, list) else picked


def chart_key(key: str) -> str:
    """The widget key for a clickable chart. Closing the school card (X, Escape or a click outside) reruns the script
    with the chart's selection still held; bumping the key remounts the chart with nothing selected, so the dimming
    clears and the same school can be clicked again."""
    nonce = st.session_state.setdefault("chart_nonce", {})
    if st.session_state.get("card_open") == key:
        nonce[key] = nonce.get(key, 0) + 1
        st.session_state["card_open"] = None
        st.session_state["opened_for"] = None
    return f"{key}-{nonce.get(key, 0)}"


def open_school_if_clicked(L: D.Landscape, event, key: str):
    """Open the school card once per click; a persisting chart selection must not reopen it on every rerun."""
    name = selected_point(event)
    token = f"{key}:{name}" if name else None
    if not name:
        st.session_state["opened_for"] = None  # a cleared selection lets the same school open again later
    if name and st.session_state.get("opened_for") != token:
        st.session_state["opened_for"] = token
        st.session_state["card_open"] = key
        school_card(L, name)


def watch_style(df: pd.DataFrame, column: str, flagged: set[str]):
    def style(col):
        return [f"background-color: {WATCH_TINT}; color: {WATCH_INK}; font-weight: 700" if v in flagged else "" for v in col]
    return df.style.apply(style, subset=[column])


# ---------------------------------------------------------------- school card (one detail, everywhere)

@st.dialog("School", width="large", on_dismiss="rerun")
def school_card(L: D.Landscape, school: str):
    cov = next((s for s in L.coverage if s["school"] == school), None)
    if not cov:
        body("No record for this school.")
        return
    title(school)
    bits = []
    if cov["orgs"] > 0:
        bits.append(f"{plural(cov['orgs'], 'organization')} · {plural(cov['programs'], 'program')}")
    if cov["school_enrollment"] is not None:
        bits.append(f"enrollment {fmt(cov['school_enrollment'])} (District, SY2025-26)")
    if cov["grade_org"]:
        bits.append(f"grades {cov['grade_org']}")
    if cov["setting"]:
        bits.append(cov["setting"])
    label(" · ".join(bits))
    if cov.get("note"):
        st.markdown(f'<p class="sdp-note">{cov["note"]}</p>', unsafe_allow_html=True)
    if cov["orgs"] == 0:
        st.markdown(f'<p class="sdp-watch"><b>None listed.</b> No CCR CoP program listed this school for 2026-27. '
                    f'{L.overview["programs_no_school"]} programs did not list any schools, so one of them may still be here.</p>',
                    unsafe_allow_html=True)
        body(pses_sentence(cov))
        return
    so = next((s for s in L.school_orgs if s["school"] == school), None)
    if so:
        have = [GRADE_NAMES[g] for g in D.GRADES if so[g]]
        missing = [GRADE_NAMES[g] for g in D.GRADES if not so[g]]
        line = "Grades where a CoP member reported students: " + (", ".join(have) if have else "none")
        if have and missing:
            line += ". None reported for " + ", ".join(missing)
        body(line + ".")
    sg = L.school_goals.get(school, {"covered": [], "not_covered": []})
    body("Goal areas a CoP member here selected: " + ("; ".join(sg["covered"]) or "none") + ".")
    body("Goal areas no CoP member here selected: " + ("; ".join(sg["not_covered"]) or "none") + ".")
    body(pses_sentence(cov))
    rows = [r for r in L.enrollment if r["school"] == school]
    table = []
    for o in sorted({r["organization"] for r in rows}):
        for r in rows:
            if r["organization"] != o:
                continue
            table.append({"Organization": D.org_label(o), "Program": r["program"],
                          "9th": fmt(r["g9"]), "10th": fmt(r["g10"]), "11th": fmt(r["g11"]), "12th": fmt(r["g12"]),
                          "Total": "Not reported" if not r["reported"] else fmt(r["total"]) + (" *" if r["round"] else "")})
    body_rows = [[r["Organization"], r["Program"], r["9th"], r["10th"], r["11th"], r["12th"],
                  (r["Total"], "watchcell") if r["Total"] == "Not reported" else r["Total"]] for r in table]
    ge = cov.get("grade_enrollment")
    share_note = ""
    if ge and rows:
        reported = [r for r in rows if r["reported"]]
        combined = {g: sum(r[k] or 0 for r in reported) for g, k in (("9", "g9"), ("10", "g10"), ("11", "g11"), ("12", "g12"))}
        combined_total = sum(combined.values())
        hs_total = sum(v for v in ge.values() if v)
        def share(num, den):
            if not den:
                return ""
            if num > den:
                return ("over 100%", "total")
            return f"{num / den:.0%}" if num else "0%"
        over = [g for g in ("9", "10", "11", "12") if ge[g] and combined[g] > ge[g]]
        if len(reported) > 1:
            body_rows.append(("__row__", "total", [("All CoP programs combined", "total"), (f"{len(reported)} with numbers", "muted")]
                              + [(fmt(combined[g]), "total") for g in ("9", "10", "11", "12")] + [(fmt(combined_total), "total")]))
        body_rows.append(("__row__", "", [("School enrollment, SY2025-26", "muted"), ("District count", "muted")]
                          + [(fmt(ge[g]), "muted") for g in ("9", "10", "11", "12")] + [(fmt(hs_total), "muted")]))
        body_rows.append(("__row__", "total", [("Share of grade reached, at most", "total"), ""]
                          + [share(combined[g], ge[g]) if isinstance(share(combined[g], ge[g]), tuple) else (share(combined[g], ge[g]), "total")
                             for g in ("9", "10", "11", "12")]
                          + [share(combined_total, hs_total) if isinstance(share(combined_total, hs_total), tuple) else (share(combined_total, hs_total), "total")]))
        share_note = (" The share divides the programs&#39; reported students by the District&#39;s SY2025-26 enrollment in that grade. "
                      "Programs count their own students, so a student in two programs is counted twice: the share can run over 100%, and "
                      "a share under 100% can still include the same students more than once. Read it as the most the programs could be reaching, "
                      "not a count of distinct students.")
        if over:
            share_note += (f" Here the programs together reported more students than the grade has in " + ", ".join(g + "th" for g in over)
                           + " grade, so some students must be counted in more than one program, or some counts are planned sizes.")
    html_table(["Organization", "Program", ("9th", "num"), ("10th", "num"), ("11th", "num"), ("12th", "num"), ("Total", "num")], body_rows)
    label("A blank cell was empty in the submission, or the form had no box for that grade. An asterisk marks counts that are all "
          "multiples of 5, which usually means a planned group size rather than actual students." + share_note)


# ---------------------------------------------------------------- map

def fit_view(boundary: dict, height: int, pad: float = 0.06) -> tuple[float, float, float]:
    """Center and zoom that fit the city boundary into a map of this height, whatever its width."""
    ring = boundary["geometry"]["coordinates"][0]
    lats = [p[1] for p in ring]
    lons = [p[0] for p in ring]

    def merc_y(lat):
        return (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2

    span = abs(merc_y(min(lats)) - merc_y(max(lats))) * (1 + 2 * pad)
    zoom = math.log2(height / (span * 512))
    mid_y = (merc_y(min(lats)) + merc_y(max(lats))) / 2
    center_lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * mid_y))))
    return center_lat, (min(lons) + max(lons)) / 2, zoom


def nudge_apart(pts: list[dict], zoom: float):
    """Spread circles that would overlap at the initial zoom, so each can be hovered and clicked.

    A high school and its Educational Options program share a point, and the Kensington schools sit a few
    hundred meters apart. Positions relax in pixel space at the initial zoom, bigger circles moving less, and a
    hairline from each moved circle points back to its true location.
    """
    scale = 512 / (2 * math.pi) * (2 ** zoom)

    def to_px(lat, lon):
        return scale * (math.radians(lon) + math.pi), scale * (math.pi - math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))

    def to_geo(x, y):
        return math.degrees(2 * math.atan(math.exp(math.pi - y / scale)) - math.pi / 2), math.degrees(x / scale - math.pi)

    for p in pts:
        p["_x"], p["_y"] = to_px(p["lat"], p["lon"])
        p["_x0"], p["_y0"] = p["_x"], p["_y"]
    for _ in range(80):
        moved = False
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                a, b = pts[i], pts[j]
                dx, dy = b["_x"] - a["_x"], b["_y"] - a["_y"]
                d = math.hypot(dx, dy)
                want = a["size"] / 2 + b["size"] / 2 + NUDGE_PX / 4
                if d >= want:
                    continue
                if d < 1e-6:
                    dx, dy, d = 1.0, 0.4, math.hypot(1.0, 0.4)
                push = (want - d) / d
                wa = b["size"] / (a["size"] + b["size"])
                a["_x"] -= dx * push * wa
                a["_y"] -= dy * push * wa
                b["_x"] += dx * push * (1 - wa)
                b["_y"] += dy * push * (1 - wa)
                moved = True
        if not moved:
            break
    for p in pts:
        if math.hypot(p["_x"] - p["_x0"], p["_y"] - p["_y0"]) > p["size"] / 2:
            p["lat0"], p["lon0"] = p["lat"], p["lon"]
        p["lat"], p["lon"] = to_geo(p["_x"], p["_y"])


def build_map(L: D.Landscape, highlight_org: str = "", height: int = 560) -> go.Figure:
    """Every district high school. Navy = has a partner, sized by organizations; amber = none listed.

    With highlight_org, that organization's schools are accent and every other school recedes to grey.
    """
    by_school = rows_by_school(L)
    pts = []
    for s in L.coverage:
        if s["lat"] is None or s["virtual"]:
            continue
        rows = by_school.get(s["school"], [])
        none = s["orgs"] == 0
        mine = bool(highlight_org) and any(r["organization"] == highlight_org for r in rows)
        orgs = sorted({D.org_label(r["organization"]) for r in rows})
        if none:
            hover = (f"<b>{s['school']}</b><br>None listed · {fmt(s['school_enrollment'])} students · grades {s['grade_org'] or ''}"
                     + (f"<br>{s['setting']}" if s["setting"] else ""))
        else:
            hover = f"<b>{s['school']}</b><br>{plural(s['orgs'], 'organization')} · {plural(s['programs'], 'program')}<br>" + "; ".join(orgs)
        if none:
            color, line_color, opacity = WATCH, INK, 1.0
        elif highlight_org:
            color, line_color, opacity = (ACCENT, SURFACE, 0.95) if mine else (CHART_CONTEXT, SURFACE, 0.6)
        else:
            color, line_color, opacity = CHART_1, SURFACE, 0.85
        pts.append({"school": s["school"], "short": s["short"], "lat": s["lat"], "lon": s["lon"],
                    "size": SIZE_PX[1] if none else SIZE_PX[max(1, min(4, s["orgs"]))],
                    "color": color, "opacity": opacity, "line_color": line_color, "hover": hover,
                    "label": s["short"] if (highlight_org and mine) or (not highlight_org and s["orgs"] >= 3) else ""})
    center_lat, center_lon, zoom = fit_view(L.boundary, height)
    nudge_apart(pts, zoom)
    df = pd.DataFrame(pts)
    ring = L.boundary["geometry"]["coordinates"][0]
    fig = go.Figure()
    fig.add_trace(go.Scattermap(lon=[p[0] for p in ring], lat=[p[1] for p in ring], mode="lines",
                                line=dict(color=INK_MUTED, width=1), hoverinfo="skip", showlegend=False))
    for p in pts:
        if "lat0" in p:
            fig.add_trace(go.Scattermap(lon=[p["lon0"], p["lon"]], lat=[p["lat0"], p["lat"]], mode="lines",
                                        line=dict(color=INK_MUTED, width=1), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scattermap(lon=df["lon"], lat=df["lat"], mode="markers",
                                marker=dict(size=df["size"] + 3, color=df["line_color"], opacity=1, sizemode="diameter"),
                                hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scattermap(
        lon=df["lon"], lat=df["lat"], mode="markers+text", text=df["label"], textposition="middle right",
        textfont=dict(size=11, color=INK_MUTED, family=FONT),
        marker=dict(size=df["size"], color=df["color"], opacity=df["opacity"], sizemode="diameter"),
        customdata=df["school"], hovertext=df["hover"], hoverinfo="text", showlegend=False, name="schools",
    ))
    fig.update_layout(map=dict(style="carto-positron", center=dict(lat=center_lat, lon=center_lon), zoom=zoom),
                      margin=dict(l=0, r=0, t=0, b=0), height=height,
                      hoverlabel=dict(bgcolor=SURFACE, font=dict(family=FONT, color=INK, size=12), bordercolor=LINE))
    return fig


def wrap_label(text: str, width: int = 22) -> str:
    """Break a long bar label into two lines at the space nearest its middle, so it is never clipped."""
    if len(text) <= width or " " not in text:
        return text
    mid = len(text) // 2
    cut = min((i for i, ch in enumerate(text) if ch == " "), key=lambda i: abs(i - mid))
    return text[:cut] + "<br>" + text[cut + 1:]


def hbar(items: list[dict], value: str, name: str, color_fn, text_fn, hover_fn, customdata=None, xmax=None, height=None) -> go.Figure:
    """A sorted horizontal bar chart in the house style: one series, direct labels, no plot frame."""
    labels = [wrap_label(str(r[name])) for r in items]
    longest = max((len(line) for lab in labels for line in lab.split("<br>")), default=10)
    fig = go.Figure(go.Bar(
        x=[r[value] for r in items], y=labels, orientation="h",
        marker=dict(color=[color_fn(r) for r in items]),
        text=[text_fn(r) for r in items], textposition="outside", cliponaxis=False,
        customdata=customdata or [r[name] for r in items],
        hovertext=[hover_fn(r) for r in items], hoverinfo="text",
    ))
    chart_layout(fig, height=height or max(200, 26 * len(items) + 30), margin=dict(l=7 * longest + 16, r=170, t=0, b=0),
                 xaxis=dict(range=[0, xmax or max(r[value] for r in items) * 1.15], showgrid=True, gridcolor=LINE, zeroline=False, showticklabels=False),
                 yaxis=dict(autorange="reversed", tickfont=dict(size=13, color=INK)))
    return fig


# ---------------------------------------------------------------- screens

def screen_operating(L: D.Landscape, at: str):
    o = L.overview
    title(f"{o['programs']} programs from {o['organizations']} CCR CoP organizations listed {o['schools_partnered']} of the "
          f"{o['district_schools']} district high schools")
    reflect("Does this match where you thought the cohort was working? Which part of the city surprises you?")
    share = o["schools_partnered"] / max(1, o["district_schools"])
    student_share = o["students_none"] / max(1, o["district_students"])
    kpis([
        (f"{o['schools_partnered']} <small>of {o['district_schools']}</small>", f"district high schools with a CoP member listed ({share:.0%})", ""),
        (f"{o['schools_multi']}", f"schools with two or more organizations; {o['schools_3plus']} with three or more", ""),
        (f"{o['schools_none']}", f"district high schools with no CoP member listed; {fmt(o['students_none'])} students, {student_share:.0%} of enrollment", ""),
        (f"{o['programs_no_school']} <small>of {o['programs']}</small>", "programs listed no schools, so they are not on the map", ""),
    ])
    event = st.plotly_chart(build_map(L), width="stretch", on_select="rerun", selection_mode="points", key=chart_key("map-operating"),
                            config={"displayModeBar": False})
    open_school_if_clicked(L, event, "map-operating")
    top = [s for s in L.coverage if s["orgs"] > 0][:3]
    body("CoP members are the organizations in the College and Career Readiness Community of Practice; other District partners are not shown. "
         "Navy circles are schools with at least one CoP member, sized by how many listed them; amber circles are the "
         f"{o['schools_none']} district high schools with no CoP member listed. Most organizations overlap at "
         + ", ".join(f"{s['short']} ({s['orgs']})" for s in top[:-1]) + f" and {top[-1]['short']} ({top[-1]['orgs']})"
         + ". Click any circle to see who is there.")


def screen_sharing(L: D.Landscape, at: str):
    o = L.overview
    title(f"{o['schools_3plus']} schools host three or more organizations, and {o['schools_multi']} host two or more")
    reflect("Where two or more of you are in the same building: are you reaching the same students, the same grades, the same "
            "goal areas? Who should talk before the next submission?")
    left, right = st.columns([1.1, 1])
    with left, st.container(border=True):
        heading("Schools with two or more organizations, most first")
        items = [s for s in L.coverage if s["orgs"] >= 2]
        fig = hbar(items, "orgs", "short",
                   color_fn=lambda r: CHART_1,
                   text_fn=lambda r: f"{plural(r['orgs'], 'organization')} · {plural(r['programs'], 'program')}",
                   hover_fn=lambda r: f"<b>{r['school']}</b><br>{r['org_list']}",
                   customdata=[r["school"] for r in items], xmax=5.2)
        event = st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key=chart_key("bars-sharing"),
                                config={"displayModeBar": False})
        open_school_if_clicked(L, event, "bars-sharing")
        label("Click a bar to see who is at that school. Organizations that listed a school without enrollment numbers still count.")
    with right, st.container(border=True):
        heading("Organizations that share the most schools")
        pairs = L.org_pairs[:8]
        html_table(["Organizations", ("Shared schools", "num"), ("Shared schools where both gave enrollment numbers", "num")],
                   [[f"{D.org_label(p['org_a'])} + {D.org_label(p['org_b'])}", p["schools"], p["with_numbers_both"]] for p in pairs])
        with st.expander("Which schools each pair shares"):
            for p in pairs:
                st.markdown(f"**{D.org_label(p['org_a'])} + {D.org_label(p['org_b'])}**: " + "; ".join(p["school_list"]))


def screen_gaps(L: D.Landscape, at: str):
    o = L.overview
    title(f"{o['schools_none']} district high schools have no CoP member listed, about {fmt(o['students_none'])} students")
    reflect("Which of these schools could one of you reach next year? Is there a reason none or fewer of us are there? What would need to change to expand to these schools?")
    none = [s for s in L.coverage if s["orgs"] == 0]
    surveyed = [s for s in L.coverage if s.get("pses_tier") not in (None, "Suppressed") and s.get("pses_ci_high") is not None]
    suppressed = sum(1 for s in L.coverage if s.get("pses_tier") == "Suppressed")
    hs_avg = next((s["pses_hs_avg"] for s in surveyed), None)
    district_mean = next((s["pses_district_mean"] for s in L.coverage if s.get("pses_district_mean")), None)
    position = {s["school"]: s["pses_position"] for s in surveyed}
    below = sorted([s for s in surveyed if position[s["school"]] == "below"], key=lambda s: s["pses_ci_high"])
    about = [s for s in surveyed if position[s["school"]] == "about"]
    above = [s for s in surveyed if position[s["school"]] == "above"]
    with st.container(border=True):
        if hs_avg is None:
            heading("Students' reported access to college and career activities")
            body("The survey file is not available, so this view is empty.")
        else:
            none_b = [s for s in below if s["orgs"] == 0]
            crowded = [s for s in below if s["orgs"] >= 3]
            body("Each spring, students answer the Philly School Experience Survey. One question asks whether their school has activities "
                 "to learn about jobs, college, or training after high school, and whether all students can take part.")
            heading(f"On the 2026 survey, students at {len(below)} of the {len(surveyed)} surveyed high schools reported less access to "
                    f"college and career activities than the high school average, even at the top of their likely range")
            items = [
                f"<li><b>{len(below)} of {len(surveyed)}</b> surveyed district high schools are below the high school average of "
                f"<b>{hs_avg:.0f}%</b> across their whole likely range; <b>{len(about)}</b> cannot be told apart from the average and "
                f"<b>{len(above)}</b> are above it.</li>",
            ]
            if below:
                one_b = [s for s in below if s["orgs"] == 1]
                if none_b:
                    items.append(f"<li><b>{len(none_b)}</b> of the {len(below)} {'has' if len(none_b) == 1 else 'have'} no CoP member listed: " + ", ".join(x["short"] for x in none_b) + ".</li>")
                if one_b:
                    items.append(f"<li><b>{len(one_b)}</b> have only one organization: "
                                 + ", ".join(f"{x['short']} ({D.org_label(x['org_names'][0])})" for x in one_b) + ".</li>")
                if crowded:
                    items.append(f"<li><b>{len(crowded)}</b> have three or more organizations and students still report less access: "
                                 + ", ".join(x["short"] for x in crowded) + ".</li>")
                items.append("<li>The lowest are " + ", ".join(f"{x['short']} ({x['pses_pct_all']:.0f}%, likely range {x['pses_ci_low']:.0f} to {x['pses_ci_high']:.0f}%)" for x in below[:3]) + ".</li>")
            none_sup = [s for s in none if s.get("pses_tier") == "Suppressed"]
            if none_sup:
                items.append(f"<li><b>{len(none_sup)}</b> of the {len(none)} schools with no CoP member listed did not meet the survey&#39;s "
                             "response threshold, so students&#39; answers are not reported: " + ", ".join(x["short"] for x in none_sup)
                             + ". Low participation can itself point to need.</li>")
            st.markdown('<ul class="sdp-findings">' + "".join(items) + "</ul>", unsafe_allow_html=True)
            ex_b = below[0] if below else None
            ex_a = min(about, key=lambda x: abs(x["pses_pct_all"] - hs_avg)) if about else None
            example = ""
            if ex_b and ex_a:
                example = (f"For example, {ex_b['short']} shows {ex_b['pses_pct_all']:.0f}% with a likely range of {ex_b['pses_ci_low']:.0f} to "
                           f"{ex_b['pses_ci_high']:.0f}%, all under {hs_avg:.0f}%, so it counts. {ex_a['short']} shows {ex_a['pses_pct_all']:.0f}% "
                           f"with a likely range of {ex_a['pses_ci_low']:.0f} to {ex_a['pses_ci_high']:.0f}%, which crosses {hs_avg:.0f}%, so it is "
                           "about average.")
            with st.expander("More about the survey question and the likely range"):
                st.markdown(
                '<div class="sdp-measure">'
                '<div>The exact question: <span class="q">"Even if you don\'t do this yourself, does your school have these activities for '
                'students (before, during, or after school)?"</span> For the activity <span class="q">"Learn about jobs, college, or training '
                'after high school"</span> they could answer:</div>'
                '<ul class="opts"><li>Yes, all students can do this.</li><li>Yes, but only some students can do this.</li>'
                '<li>No, our school does not have this.</li></ul>'
                '<div style="margin-top:6px"><span class="q">The percentage</span> is the share of a school&#39;s respondents who chose the first answer.</div>'
                '<div style="margin-top:6px"><span class="q">The likely range</span> allows for the fact that only some students answered. '
                'If every student had answered, the school&#39;s true share would almost certainly fall somewhere in that range. The range is '
                'narrow where many students answered and wide where few did.</div>'
                '<div style="margin-top:6px"><span class="q">Below average</span> means the whole likely range sits under the high school '
                f'average of {hs_avg:.0f}%, so the gap is real and not a quirk of who happened to answer. ' + example + '</div>'
                f'<div style="margin-top:6px">The high school average is the simple average across the {len(surveyed)} district high schools '
                f'that met the survey&#39;s response threshold; {suppressed} did not. Those with no CoP member are in the table below, marked as not meeting the threshold.</div>'
                f'<div class="src">Philly School Experience Survey (PSES), SY25-26, enrichment analysis, College &amp; Career Readiness domain. '
                f'The likely range is a 95% confidence interval (Wilson score) from each school&#39;s respondent count on this item. The survey&#39;s '
                f'all-school district mean is {district_mean:.0f}%. Enrollment is the District&#39;s SY2025-26 count, all grades.</div>'
                '</div>', unsafe_allow_html=True)
            rows = {s["ulcs"]: s for s in below}
            for s in none:
                rows.setdefault(s["ulcs"], s)
            def survey_cell(s):
                if s.get("pses_tier") == "Suppressed":
                    return ("Did not meet response threshold", "watchcell")
                if s.get("pses_tier") is None:
                    return ("Not surveyed", "muted")
                word = position.get(s["school"], "about")
                return f"{s['pses_pct_all']:.0f}% · {word} average"
            def order(s):
                missing = s.get("pses_tier") in (None, "Suppressed")
                return (s["orgs"] > 0, not missing, s["pses_pct_all"] if not missing else -1)
            merged = sorted(rows.values(), key=order)
            heading(f"{len(merged)} schools to discuss: no CoP member listed, below the survey average, or both")
            def hs_enrollment(s):
                ge = s.get("grade_enrollment")
                return sum(v for v in ge.values() if v) if ge else s.get("school_enrollment")
            def slots_cell(s):
                if s["orgs"] == 0:
                    return ("0", "flag")
                if not s["slots"] and s["programs_without_numbers"]:
                    return ("Not reported", "watchcell")
                return fmt(s["slots"]) + (f" · {plural(s['programs_without_numbers'], 'program')} not reported" if s["programs_without_numbers"] else "")
            def slot_share(s):
                den = hs_enrollment(s)
                if s["orgs"] == 0 or not den or (not s["slots"] and s["programs_without_numbers"]):
                    return ("", "muted")
                if s["slots"] > den:
                    return "over 100%"
                return f"{s['slots'] / den:.0%}"
            html_table(["School", ("Students who say all students can learn about jobs, college, or training", "num"),
                        ("Survey response rate", "num"), ("CCR CoP organizations at school", "num"), ("CoP slots reported", "num"),
                        ("Enrollment, grades 9-12", "num"), ("Slots as a share of enrollment, at most", "num"), "School type"],
                       [("__row__", "watch" if x["orgs"] == 0 else "",
                         [x["school"] + (" *" if x.get("note") else ""), survey_cell(x), rate_text(x), (str(x["orgs"]), "flag" if x["orgs"] == 0 else ""),
                          slots_cell(x), fmt(hs_enrollment(x)), slot_share(x), (x["setting"] or "", "muted")]) for x in merged])
            for x in merged:
                if x.get("note"):
                    label(f"* {x['short']}: {x['note']}")
            label("Amber rows have no CoP member listed. Schools that did not meet the response threshold had too few students answer the survey "
                  "for results to be reported; low participation can itself point to need. "
                  "Slots are the students CoP programs reported at the school, added up; a program that listed the school but gave no student "
                  "numbers shows as not reported and adds nothing. Programs count their own students, so a student in two programs is counted twice: the share can run over "
                  "100%, and a share under 100% can still include the same students more than once. Read it as the most the programs could be "
                  f"reaching. Enrollment is the District's SY2025-26 count for grades 9 to 12. {o['programs_no_school']} programs listed no schools, so some of these may "
                  "have a CoP member after all. Other District partners are not counted here. Charter high schools are not included, and neither are "
                  "alternative schools (EOP, accelerated, justice and intervention programs), whose models and students differ from what CoP programs offer. "
                  "School type is from the District's master school list: neighborhood schools admit by catchment, citywide and special "
                  "admission schools draw from across the city.")


def screen_organization(L: D.Landscape, at: str):
    orgs = L.organizations
    if "org" not in st.session_state or st.session_state.org not in orgs:
        st.session_state.org = orgs[0]
    org = st.selectbox("Your organization", orgs, format_func=D.org_label, key="org")
    name = D.org_label(org)
    mine = [r for r in L.org_shared if r["organization"] == org]
    shared = [r for r in mine if r["others"] > 0]
    if not mine:
        title(f"{name} listed no schools this year")
        st.markdown(f'<p class="sdp-watch"><b>No schools listed.</b> {name} cannot appear on the map or in any school\'s count until its '
                    f'submission names the schools it works in.</p>', unsafe_allow_html=True)
    else:
        title(f"{name} listed {plural(len(mine), 'school')}; {len(shared)} of them have other organizations")
    reflect("Which other partner(s) are at your schools that you have not spoken with? Is there a school on the gaps screen that fits your model?")
    only_you = sum(1 for r in mine if r["others"] == 0)
    partners = {p["org_b"] if p["org_a"] == org else p["org_a"] for p in L.org_pairs if org in (p["org_a"], p["org_b"])}
    my_goal_count = len({lab for p in L.programs if p["Organization"] == org for key, lab in D.GOALS if p.get(key) is True})
    kpis([
        (f"{len(mine)}", "schools you listed", ""),
        (f"{only_you}", "schools where you are the only organization listed", ""),
        (f"{len(partners)}", "organizations that share a school with you", ""),
        (f"{my_goal_count} <small>of 7</small>", "goal areas your programs selected", ""),
    ])
    left, right = st.columns([1.1, 1])
    with left, st.container(border=True):
        heading("Where you work, against the cohort")
        event = st.plotly_chart(build_map(L, highlight_org=org, height=420), width="stretch", on_select="rerun",
                                selection_mode="points", key=chart_key("map-org"), config={"displayModeBar": False})
        open_school_if_clicked(L, event, "map-org")
        label("Your schools in blue; the rest of the cohort in grey; amber where no CoP member is listed.")
    with right, st.container(border=True):
        heading("Organizations you share the most schools with")
        pairs = [p for p in L.org_pairs if org in (p["org_a"], p["org_b"])][:6]
        if pairs:
            items = [{"other": D.org_label(p["org_b"] if p["org_a"] == org else p["org_a"]), "schools": p["schools"],
                      "list": "; ".join(p["school_list"])} for p in pairs]
            fig = hbar(items, "schools", "other", color_fn=lambda r: CHART_1,
                       text_fn=lambda r: plural(r["schools"], "shared school"),
                       hover_fn=lambda r: f"<b>{r['other']}</b><br>{r['list']}", height=max(160, 30 * len(items) + 30))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        else:
            body("No other organization listed any of your schools.")
    with st.container(border=True):
        heading("Your schools and who else is there")
        if mine:
            cov_by_school = {s["school"]: s for s in L.coverage}
            html_table(["School", "Other organizations there", ("Your enrollment", "num"), "Students who say all students can learn about jobs, college, or training"],
                       [[r["school"], "; ".join(D.org_label(x) for x in r["others_list"]) or "Only you",
                         ("Not reported", "watchcell") if r["own_students"] is None else fmt(r["own_students"]),
                         pses_cell(cov_by_school.get(r["school"], {}))] for r in mine], max_height=420)
        else:
            body("Nothing to show until schools are listed.")
    left, right = st.columns([1, 1])
    with left, st.container(border=True):
        heading("Your goal areas, against the cohort")
        my_goals = set()
        for p in L.programs:
            if p["Organization"] == org:
                my_goals.update(lab for key, lab in D.GOALS if p.get(key) is True)
        items = [{"goal": g["goal"], "programs": g["programs"], "mine": g["goal"] in my_goals} for g in L.goal_coverage]
        fig = hbar(items, "programs", "goal",
                   color_fn=lambda r: ACCENT if r["mine"] else CHART_CONTEXT,
                   text_fn=lambda r: f"{plural(r['programs'], 'program')}" + (" · yours" if r["mine"] else ""),
                   hover_fn=lambda r: f"<b>{r['goal']}</b><br>{plural(r['programs'], 'program')} in the cohort",
                   xmax=max(1, L.overview["programs"]) * 1.2, height=240)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        label("Blue bars are goal areas one of your programs selected; grey bars are the rest of the cohort.")
    with right, st.container(border=True):
        heading("Your submission status")
        gaps = [r for r in L.data_gaps if r["organization"] == org]
        mine_programs = [p for p in L.programs if p["Organization"] == org]
        if not gaps:
            body(f"All {plural(len(mine_programs), 'program')} listed schools and enrollment numbers. Nothing to add.")
        else:
            html_table(["Program", ("Schools listed", "num"), ("Schools with enrollment numbers", "num"), "What is missing"],
                       [[r["program"], r["schools"], r["schools_reported"], (r["note"], "watchcell")] for r in gaps])
            label("Add the missing schools or numbers to your submission and this page will pick them up on its next refresh.")


# ---------------------------------------------------------------- app

def main():
    st.markdown(CSS, unsafe_allow_html=True)
    if LOGO.exists():
        st.logo(str(LOGO), size="large")
    L, at = get_landscape()
    pages = [
        st.Page(lambda: screen_operating(L, at), title="Where the cohort operates", default=True),
        st.Page(lambda: screen_sharing(L, at), title="Where partners share schools", url_path="sharing"),
        st.Page(lambda: screen_gaps(L, at), title="Where the gaps are", url_path="gaps"),
        st.Page(lambda: screen_organization(L, at), title="Your organization", url_path="organization"),
    ]
    with st.sidebar:
        st.markdown('<p class="sdp-label">SY26-27 CCR Partner Landscape</p>', unsafe_allow_html=True)
        if st.button("Refresh data from the sheet"):
            fetch_raw.clear()
            st.rerun()
        st.markdown(f'<p class="sdp-label">Data read {at}</p>', unsafe_allow_html=True)
    st.navigation(pages, position="sidebar").run()


main()
