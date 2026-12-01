"""SY26-27 CCR Partner Landscape: a meeting dashboard, one message per screen, fed by the shared Google Sheet."""
from __future__ import annotations

import datetime as dt
import math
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
MAP_ZOOM = 10.75
NUDGE_PX = 20
LOGO = Path(__file__).parent / "assets" / "office-of-strategic-partnerships-color.png"

st.set_page_config(page_title="SY26-27 CCR Partner Landscape", page_icon="🏫", layout="wide", initial_sidebar_state="auto")

CSS = f"""
<style>
html, body, [class*="st-"], .stApp, p, div, span, td, th, input, button, label {{ font-family: {FONT} !important; }}
[data-testid="stIconMaterial"], .material-symbols-rounded, span[class*="material-symbols"] {{ font-family: "Material Symbols Rounded" !important; }}
.stApp {{ color: {INK}; }}
.sdp-title {{ font-size: 24px; line-height: 30px; font-weight: 700; color: {INK}; margin: 0 0 8px 0; }}
.sdp-heading {{ font-size: 16px; line-height: 22px; font-weight: 700; color: {INK}; margin: 0 0 8px 0; }}
.sdp-body {{ font-size: 14px; line-height: 20px; color: {INK}; margin: 0 0 8px 0; }}
.sdp-label {{ font-size: 12px; line-height: 16px; color: {INK_MUTED}; margin: 0 0 16px 0; }}
.sdp-metric {{ font-size: 32px; line-height: 36px; font-weight: 700; color: {INK}; margin: 0; }}
.sdp-note {{ background: {NOTE_TINT}; border-radius: 8px; padding: 8px 12px; font-size: 14px; line-height: 20px; color: {INK}; margin: 0 0 16px 0; }}
.sdp-watch {{ background: {WATCH_TINT}; border-radius: 8px; padding: 8px 12px; font-size: 14px; line-height: 20px; color: {INK}; margin: 0 0 16px 0; }}
.sdp-watch b {{ color: {WATCH_INK}; }}
.sdp-reflect {{ border-top: 1px solid {LINE}; padding-top: 12px; margin-top: 24px; font-size: 14px; line-height: 20px; color: {INK}; }}
.sdp-reflect span {{ font-size: 12px; color: {INK_MUTED}; display: block; margin-bottom: 4px; }}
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
    return (*raw, dt.datetime.now().strftime("%d %b %Y, %I:%M %p").lstrip("0"))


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


def liveness(L: D.Landscape, at: str):
    o = L.overview
    label(f"Read from the shared Google Sheet {at}. {o['district_schools']} district high schools checked; "
          f"{o['schools_none']} with no partner listed, {o['schools_one']} with one organization. "
          f"{o['programs_no_school']} of {o['programs']} programs listed no schools.")


def reflect(text: str):
    st.markdown(f'<div class="sdp-reflect"><span>Reflect</span>{text}</div>', unsafe_allow_html=True)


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


def open_school_if_clicked(L: D.Landscape, event, key: str):
    """Open the school card once per click; a persisting chart selection must not reopen it on every rerun."""
    name = selected_point(event)
    token = f"{key}:{name}" if name else None
    if name and st.session_state.get("opened_for") != token:
        st.session_state["opened_for"] = token
        school_card(L, name)


def watch_style(df: pd.DataFrame, column: str, flagged: set[str]):
    def style(col):
        return [f"background-color: {WATCH_TINT}; color: {WATCH_INK}; font-weight: 700" if v in flagged else "" for v in col]
    return df.style.apply(style, subset=[column])


# ---------------------------------------------------------------- school card (one detail, everywhere)

@st.dialog("School", width="large")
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
        bits.append(f"{fmt(cov['school_enrollment'])} students (city school list)")
    if cov["grade_org"]:
        bits.append(f"grades {cov['grade_org']}")
    if cov["setting"]:
        bits.append(cov["setting"])
    label(" · ".join(bits))
    if cov["orgs"] == 0:
        st.markdown(f'<p class="sdp-watch"><b>None listed.</b> No partner program listed this school for 2026-27. '
                    f'{L.overview["programs_no_school"]} programs did not list any schools, so one of them may still be here.</p>',
                    unsafe_allow_html=True)
        return
    so = next((s for s in L.school_orgs if s["school"] == school), None)
    if so:
        have = [GRADE_NAMES[g] for g in D.GRADES if so[g]]
        missing = [GRADE_NAMES[g] for g in D.GRADES if not so[g]]
        line = "Grades where a partner reported students: " + (", ".join(have) if have else "none")
        if have and missing:
            line += ". None reported for " + ", ".join(missing)
        body(line + ".")
    sg = L.school_goals.get(school, {"covered": [], "not_covered": []})
    body("Goal areas a partner here selected: " + ("; ".join(sg["covered"]) or "none") + ".")
    body("Goal areas no partner here selected: " + ("; ".join(sg["not_covered"]) or "none") + ".")
    rows = [r for r in L.enrollment if r["school"] == school]
    table = []
    for o in sorted({r["organization"] for r in rows}):
        for r in rows:
            if r["organization"] != o:
                continue
            table.append({"Organization": D.org_label(o), "Program": r["program"],
                          "9th": fmt(r["g9"]), "10th": fmt(r["g10"]), "11th": fmt(r["g11"]), "12th": fmt(r["g12"]),
                          "Total": "Missing" if not r["reported"] else fmt(r["total"]) + (" *" if r["round"] else "")})
    df = pd.DataFrame(table)
    st.dataframe(watch_style(df, "Total", {"Missing"}), hide_index=True, width="stretch",
                 column_config={c: st.column_config.Column(c, width="small") for c in ("9th", "10th", "11th", "12th", "Total")})
    label("A blank cell was empty in the submission, or the form had no box for that grade. An asterisk marks counts that are all "
          "multiples of 5, which usually means a planned group size rather than actual students.")


# ---------------------------------------------------------------- map

def nudge_apart(pts: list[dict]):
    """Spread circles that would overlap at the initial zoom, so each can be hovered and clicked.

    A high school and its Educational Options program share a point, and the Kensington schools sit a few
    hundred meters apart. Positions relax in pixel space at MAP_ZOOM, bigger circles moving less, and a
    hairline from each moved circle points back to its true location.
    """
    scale = 512 / (2 * math.pi) * (2 ** MAP_ZOOM)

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
    nudge_apart(pts)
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
    fig.update_layout(map=dict(style="carto-positron", center=dict(lat=40.02, lon=-75.13), zoom=MAP_ZOOM),
                      margin=dict(l=0, r=0, t=0, b=0), height=height,
                      hoverlabel=dict(bgcolor=SURFACE, font=dict(family=FONT, color=INK, size=12), bordercolor=LINE))
    return fig


def hbar(items: list[dict], value: str, name: str, color_fn, text_fn, hover_fn, customdata=None, xmax=None, height=None) -> go.Figure:
    """A sorted horizontal bar chart in the house style: one series, direct labels, no plot frame."""
    fig = go.Figure(go.Bar(
        x=[r[value] for r in items], y=[r[name] for r in items], orientation="h",
        marker=dict(color=[color_fn(r) for r in items]),
        text=[text_fn(r) for r in items], textposition="outside", cliponaxis=False,
        customdata=customdata or [r[name] for r in items],
        hovertext=[hover_fn(r) for r in items], hoverinfo="text",
    ))
    chart_layout(fig, height=height or max(200, 26 * len(items) + 30), margin=dict(l=0, r=180, t=0, b=0),
                 xaxis=dict(range=[0, xmax or max(r[value] for r in items) * 1.15], showgrid=True, gridcolor=LINE, zeroline=False, showticklabels=False),
                 yaxis=dict(autorange="reversed", tickfont=dict(size=13, color=INK)))
    return fig


# ---------------------------------------------------------------- screens

def screen_operating(L: D.Landscape, at: str):
    o = L.overview
    title(f"{o['programs']} programs from {o['organizations']} organizations listed {o['schools_partnered']} of the "
          f"{o['district_schools']} district high schools")
    liveness(L, at)
    event = st.plotly_chart(build_map(L), width="stretch", on_select="rerun", selection_mode="points", key="map-operating",
                            config={"displayModeBar": False})
    open_school_if_clicked(L, event, "operating")
    top = [s for s in L.coverage if s["orgs"] > 0][:3]
    body("Navy circles are schools with at least one partner, sized by how many organizations listed them; amber circles are the "
         f"{o['schools_none']} district high schools with no partner listed. Most organizations overlap at "
         + ", ".join(f"{s['short']} ({s['orgs']})" for s in top[:-1]) + f" and {top[-1]['short']} ({top[-1]['orgs']})"
         + ". Click any circle to see who is there.")
    reflect("Does this match where you thought the cohort was working? Which part of the city surprises you?")


def screen_sharing(L: D.Landscape, at: str):
    o = L.overview
    title(f"{o['schools_3plus']} schools host three or more organizations, and {o['schools_multi']} host two or more")
    liveness(L, at)
    left, right = st.columns([1.1, 1])
    with left, st.container(border=True):
        heading("Schools with two or more organizations, most first")
        items = [s for s in L.coverage if s["orgs"] >= 2]
        fig = hbar(items, "orgs", "short",
                   color_fn=lambda r: CHART_1,
                   text_fn=lambda r: f"{plural(r['orgs'], 'organization')} · {plural(r['programs'], 'program')}",
                   hover_fn=lambda r: f"<b>{r['school']}</b><br>{r['org_list']}",
                   customdata=[r["school"] for r in items], xmax=5.2)
        event = st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key="bars-sharing",
                                config={"displayModeBar": False})
        open_school_if_clicked(L, event, "sharing")
        label("Click a bar to see who is at that school. Organizations that listed a school without enrollment numbers still count.")
    with right, st.container(border=True):
        heading("Organizations that share the most schools")
        pairs = L.org_pairs[:8]
        df = pd.DataFrame([{"Organizations": f"{D.org_label(p['org_a'])} + {D.org_label(p['org_b'])}",
                            "Shared schools": p["schools"], "Both gave numbers": p["with_numbers_both"]} for p in pairs])
        st.dataframe(df, hide_index=True, width="stretch",
                     column_config={"Shared schools": st.column_config.Column("Shared schools", width="small"),
                                    "Both gave numbers": st.column_config.Column("Both gave numbers", width="small")})
        with st.expander("Which schools each pair shares"):
            for p in pairs:
                st.markdown(f"**{D.org_label(p['org_a'])} + {D.org_label(p['org_b'])}**: " + "; ".join(p["school_list"]))
    reflect("Where two or more of you are in the same building: are you reaching the same students, the same grades, the same "
            "goal areas? Who should talk before the next submission?")


def screen_gaps(L: D.Landscape, at: str):
    o = L.overview
    title(f"{o['schools_none']} district high schools have no partner listed, about {fmt(o['students_none'])} students")
    liveness(L, at)
    st.markdown('<p class="sdp-note">Proposed threshold: a school counts as a gap when no partner program listed it this year. '
                'Schools with one organization are shown below for discussion, not flagged.</p>', unsafe_allow_html=True)
    left, right = st.columns([1.15, 1])
    none = [s for s in L.coverage if s["orgs"] == 0]
    none.sort(key=lambda s: (D.SETTING_ORDER.index(s["setting"]) if s["setting"] in D.SETTING_ORDER else 9, -(s["school_enrollment"] or 0)))
    with left, st.container(border=True):
        heading("No partner listed, grouped by school type, largest first")
        df = pd.DataFrame([{"Status": "None listed", "School type": s["setting"] or "Not categorized", "School": s["school"],
                            "Grades": s["grade_org"] or "", "Students": s["school_enrollment"]} for s in none])
        st.dataframe(watch_style(df, "Status", {"None listed"}), hide_index=True, width="stretch", height=36 * len(df) + 40,
                     column_config={"Students": st.column_config.ProgressColumn("Students", format="%d", min_value=0,
                                                                                  max_value=int(df["Students"].max() or 1)),
                                    "Status": st.column_config.Column("Status", width="small"),
                                    "Grades": st.column_config.Column("Grades", width="small")})
        label(f"Students are from the city school list. {o['programs_no_school']} programs listed no schools, so some of these may "
              "have a partner after all. Charter high schools are not included. CTE is career and technical education; EOP is the "
              "district's Educational Options Program.")
    with right, st.container(border=True):
        heading(f"One organization listed, {o['schools_one']} schools")
        one = [s for s in L.coverage if s["orgs"] == 1]
        one.sort(key=lambda s: -(s["school_enrollment"] or 0))
        df1 = pd.DataFrame([{"School": s["school"], "The one organization": D.org_label(s["org_names"][0]) if s["org_names"] else "",
                             "Students": s["school_enrollment"]} for s in one])
        st.dataframe(df1, hide_index=True, width="stretch", height=min(36 * len(df1) + 40, 36 * len(none) + 40),
                     column_config={"Students": st.column_config.NumberColumn("Students", format="%d", width="small")})
        label("Plain text on purpose: one organization at a school is not a problem by itself. It is where a second partner would add the most.")
    reflect("Which of the neighborhood high schools at the top could one of you reach next year? Is there a reason none of us are there?")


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
        liveness(L, at)
        st.markdown(f'<p class="sdp-watch"><b>No schools listed.</b> {name} cannot appear on the map or in any school\'s count until its '
                    f'submission names the schools it works in.</p>', unsafe_allow_html=True)
    else:
        title(f"{name} listed {plural(len(mine), 'school')}; {len(shared)} of them have other organizations")
        liveness(L, at)
    left, right = st.columns([1, 1.1])
    with left, st.container(border=True):
        heading("Where you work, against the cohort")
        event = st.plotly_chart(build_map(L, highlight_org=org, height=420), width="stretch", on_select="rerun",
                                selection_mode="points", key="map-org", config={"displayModeBar": False})
        open_school_if_clicked(L, event, "org")
        label("Your schools in blue; the rest of the cohort in grey; amber where no partner is listed.")
    with right, st.container(border=True):
        heading("Your schools and who else is there")
        if mine:
            df = pd.DataFrame([{"School": r["school"],
                                "Other organizations there": "; ".join(D.org_label(x) for x in r["others_list"]) or "Only you",
                                "Your enrollment": "Missing" if r["own_students"] is None else fmt(r["own_students"])} for r in mine])
            st.dataframe(watch_style(df, "Your enrollment", {"Missing"}), hide_index=True, width="stretch", height=min(420, 36 * len(df) + 40),
                         column_config={"School": st.column_config.Column("School", width="medium"),
                                        "Other organizations there": st.column_config.Column("Other organizations there", width="large"),
                                        "Your enrollment": st.column_config.Column("Your enrollment", width="small")})
        else:
            body("Nothing to show until schools are listed.")
    left, right = st.columns([1, 1.1])
    with left, st.container(border=True):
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
    with right, st.container(border=True):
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
    with st.container(border=True):
        heading("Your submission status")
        gaps = [r for r in L.data_gaps if r["organization"] == org]
        mine_programs = [p for p in L.programs if p["Organization"] == org]
        if not gaps:
            body(f"All {plural(len(mine_programs), 'program')} listed schools and enrollment numbers. Nothing to add.")
        else:
            df = pd.DataFrame([{"Status": "Missing", "Program": r["program"], "Schools listed": r["schools"],
                                "Schools with numbers": r["schools_reported"], "What is missing": r["note"]} for r in gaps])
            st.dataframe(watch_style(df, "Status", {"Missing"}), hide_index=True, width="stretch",
                         column_config={"Status": st.column_config.Column("Status", width="small"),
                                        "Schools listed": st.column_config.Column("Schools listed", width="small"),
                                        "Schools with numbers": st.column_config.Column("Schools with numbers", width="small")})
            label("Add the missing schools or numbers to your submission and this page will pick them up on its next refresh.")
    reflect("Who is at your schools that you have not spoken with? Is there a school on the gaps screen that fits your model?")


def screen_about(L: D.Landscape, at: str):
    title("Where the numbers come from, and what was repaired")
    liveness(L, at)
    with st.container(border=True):
        heading("Definitions")
        st.markdown("""
- Goal areas are the seven district College and Career Readiness (CCR) goal areas each program selected on its form. "Other" is whatever the program wrote in itself.
- Overlap counts organizations, not programs. LULAC (LNESC) runs three federal TRIO programs and Philadelphia Academies, Inc. runs five programs, so a school with six programs may have only four organizations in the building.
- "No partner listed" means no program in this year's submissions named the school. Schools with one organization are shown for discussion and are not flagged.
- A blank cell means nothing was entered. A zero means the program entered 0. "Missing" means a program listed a school but gave no enrollment numbers.
""")
    with st.container(border=True):
        heading("Sources")
        st.markdown(f"""
- Partner data: the SY26-27 CCR Program Data Google Sheet (tabs: Programs; Enrollment by School and Grade; Issues), read {at} and refreshed every {TTL_SECONDS // 60} minutes while this page is open.
- The school list is every district-run school with grades 9 to 12 in the City of Philadelphia's public list of schools, except the Re-Engagement Center and special settings such as the juvenile justice and student transition centers. Charter schools are left out because the goal areas are district accountability measures. School names, student counts and map locations come from that list, matched to the sheet by each school's district ID number (ULCS code). The city list may be from a different year than this year's submissions.
- Two entries in the city list were corrected: a duplicate Olney entry and an enrollment figure for The LINC that could not be right.
- Philadelphia Academies, Inc. rows in the shared sheet are shifted one column to the left, because the comma in the organization's name was read as a column break when the submissions were combined. This page shifts them back and fills in each school's name from its ULCS code.
""")
    with st.container(border=True):
        heading("Programs with schools or numbers missing")
        df = pd.DataFrame([{"Status": "Missing", "Organization": D.org_label(r["organization"]), "Program": r["program"],
                            "Schools listed": r["schools"], "Schools with numbers": r["schools_reported"], "What is missing": r["note"]}
                           for r in L.data_gaps])
        st.dataframe(watch_style(df, "Status", {"Missing"}), hide_index=True, width="stretch",
                     column_config={"Status": st.column_config.Column("Status", width="small"),
                                    "Schools listed": st.column_config.Column("Schools listed", width="small"),
                                    "Schools with numbers": st.column_config.Column("Schools with numbers", width="small")})
    with st.container(border=True):
        heading("Problems found while combining the submissions")
        st.dataframe(pd.DataFrame([{"Source file": r.get("Source file", "").replace("CCR Data Collection - ", ""), "Tab": r.get("Tab", ""),
                                    "What is wrong": r.get("What's wrong", "")} for r in L.issues]), hide_index=True, width="stretch")
    if st.button("Refresh data from the sheet"):
        fetch_raw.clear()
        st.rerun()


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
        st.Page(lambda: screen_about(L, at), title="About the data", url_path="about"),
    ]
    with st.sidebar:
        st.markdown('<p class="sdp-label">SY26-27 CCR Partner Landscape</p>', unsafe_allow_html=True)
    st.navigation(pages, position="sidebar").run()


main()
