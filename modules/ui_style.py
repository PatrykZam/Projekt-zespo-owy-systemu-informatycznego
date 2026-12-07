"""Spójny, minimalistyczny wygląd CalorieTracker (jasny i ciemny motyw)."""
from html import escape
import streamlit as st

COLORS = {"calories": "#0d9488", "protein": "#3b82f6", "fat": "#f59e0b", "carbs": "#a855f7"}


def apply_app_style():
    st.markdown("""
    <style>
    /* Bazujemy na kolorach motywu Streamlit; bez neonów i sztywnego tła. */
    /* Miejsce pod paskiem Streamlit; nagłówek nie może wchodzić pod toolbar. */
    .block-container { max-width: 1260px; padding-top: 4.25rem !important; padding-bottom: 2rem; }
    section[data-testid="stSidebar"] { border-right: 1px solid rgba(126,142,159,.16); }
    .ct-brand { display:flex; align-items:center; gap:11px; margin:4px 0 14px; }
    /* Bez position:sticky — na telefonie nagłówek nachodził na górę strony. */
    .st-key-ct_top_header { padding: 2px 0 8px; margin-bottom: 8px; }
    .ct-logo {
        display:flex; justify-content:center; align-items:center;
        width:39px; height:39px; flex-shrink:0;
        border-radius:12px; color:white; font-weight:800;
        background:linear-gradient(135deg,#0d9488,#2563eb);
    }
    .ct-brand-text { font-size:1.04rem; font-weight:770; letter-spacing:-.03em; }
    .ct-brand-sub { font-size:.72rem; opacity:.63; }
    .ct-page-head { margin: 3px 0 22px; }
    .ct-page-head h1 { font-size:clamp(1.7rem,3vw,2.4rem); letter-spacing:-.045em; line-height:1.13; margin:0 0 7px; }
    .ct-page-head p { font-size:.92rem; opacity:.68; margin:0; }
    .ct-card {
        border:1px solid rgba(126,142,159,.19);
        background:rgba(130,146,160,.035);
        border-radius:19px;
        padding:24px;
        margin-bottom:13px;
    }
    .ct-card-title { font-size:1.04rem; font-weight:730; margin:0 0 16px; }
    .ct-dashboard-layout {display:grid; grid-template-columns:235px minmax(0,1fr); align-items:center; gap:25px;}
    .ct-ring-wrap {display:flex; align-items:center; justify-content:center;}
    .ct-ring-main {font-size:25px; font-weight:770; fill:currentColor;}
    .ct-ring-sub {font-size:11px; fill:currentColor; opacity:.70;}
    .ct-ring-percent {font-size:12px; font-weight:700; fill:#0d9488;}
    .ct-macro-progress {display:grid; gap:17px;}
    .ct-macro-head {display:flex; justify-content:space-between; gap:8px; align-items:baseline; margin-bottom:7px; font-size:.86rem;}
    .ct-macro-title {font-weight:680; display:flex; align-items:center; gap:8px;}
    .ct-dot {width:9px; height:9px; flex-shrink:0; display:inline-block; border-radius:50%;}
    .ct-macro-amount {font-variant-numeric:tabular-nums; font-size:.82rem; opacity:.83;}
    .ct-track {height:8px; border-radius:10px; background:rgba(126,142,159,.20); overflow:hidden;}
    .ct-fill {height:100%; border-radius:10px;}
    .ct-metric-grid {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px;}
    .ct-metric-small {border:1px solid rgba(126,142,159,.16);border-radius:14px;padding:14px 15px; background:rgba(130,146,160,.035);}
    .ct-metric-label {opacity:.68;font-size:.81rem;margin-bottom:7px;}
    .ct-metric-value {font-size:1.22rem;font-weight:760;font-variant-numeric:tabular-nums;}
    .ct-meal-line {display:flex;justify-content:space-between;gap:12px;padding:11px 1px;border-bottom:1px solid rgba(126,142,159,.13);}
    .ct-meal-line:last-child {border-bottom:0;}
    .ct-meal-name {font-weight:610; overflow-wrap:anywhere;}
    .ct-meal-desc {font-size:.77rem; opacity:.65; margin-top:3px;}
    .ct-meal-kcal {font-weight:740;font-variant-numeric:tabular-nums;white-space:nowrap; color:#0d9488;}
    .ct-section-label {font-size:1.04rem;font-weight:730;margin:14px 0 12px;}
    .ct-muted {opacity:.67;font-size:.87rem;}
    .ct-nav-guest {opacity:.68;font-size:.84rem;margin:6px 0 14px;}
    .st-key-ct_mobile_navigation { display:none !important; }
    section[data-testid="stSidebar"] [data-testid="stButton"] button {
        justify-content:flex-start;
        padding-left:15px;
        min-height:42px;
        border-radius:11px;
        font-weight:590;
    }
    section[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"] {
        border-color:transparent;
        background:transparent;
    }
    section[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"]:hover {
        background:rgba(130,146,160,.12);
    }
    .stApp button[data-testid^="stBaseButton-primary"],
    .stApp [data-testid="stFormSubmitButton"] button {
        border:1px solid #0d9488 !important;
        background:#0d9488 !important;
        color:white !important;
        box-shadow:none !important;
    }
    .stApp button[data-testid^="stBaseButton-primary"]:hover,
    .stApp [data-testid="stFormSubmitButton"] button:hover {
        background:#0f766e !important;
        border-color:#0f766e !important;
    }
    /* Komputer: nawigacja tylko po lewej. Telefon: w jednym poziomym rzędzie. */
    @media (max-width:760px) {
        section[data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"] {
            display:none !important;
        }
        .st-key-ct_mobile_navigation {
            display:block !important;
            position:static !important;
            padding: 4px 0 13px;
            margin-bottom:12px;
            border-bottom:1px solid rgba(126,142,159,.16);
        }
        .st-key-ct_mobile_navigation [data-testid="stHorizontalBlock"] {
            gap:4px !important;
            flex-wrap:nowrap !important;
        }
        .st-key-ct_mobile_navigation [data-testid="stColumn"] {
            min-width:0 !important;
            width:25% !important;
            flex:1 1 0% !important;
        }
        .st-key-ct_mobile_navigation [data-testid="stButton"] button {
            font-size:clamp(.65rem,2.4vw,.82rem);
            white-space:nowrap;
            padding:7px 2px;
            min-height:43px;
            border-radius:11px;
            font-weight:650;
            width:100%;
        }
        .st-key-ct_top_header {padding:0 0 4px; margin-bottom:4px;}
        .block-container {
            padding:4.2rem 1rem 2rem !important;
            max-width:100%;
        }
        .ct-card {padding:17px;border-radius:16px;}
        .ct-dashboard-layout {grid-template-columns:1fr; gap:12px;}
        .ct-ring-wrap svg {max-height:215px;}
        .ct-metric-grid {grid-template-columns:repeat(2,minmax(0,1fr));}
        .ct-brand-text {font-size:.96rem;}
    }
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {scroll-behavior:auto !important;transition:none !important;}
    }
    </style>
    """, unsafe_allow_html=True)


def page_heading(title: str, subtitle: str = ""):
    st.markdown(
        f'<section class="ct-page-head"><h1>{escape(title)}</h1>'
        f'<p>{escape(subtitle)}</p></section>',
        unsafe_allow_html=True,
    )


def progress_ring(consumed: float, goal: float, size: int = 225) -> str:
    """SVG progress: turkus -> niebieski; przekroczenie celu nie znika."""
    fraction = (consumed / goal) if goal > 0 else 0
    displayed = min(max(fraction, 0), 1)
    circumference = 2 * 3.141592653589793 * 80
    fill = circumference * displayed
    ring = "" if fill <= 0 else f"""<circle cx="105" cy="105" r="80" fill="none" stroke="url(#ctEnergyRing)" stroke-width="13" stroke-linecap="round" stroke-dasharray="{fill:.2f} {circumference:.2f}" transform="rotate(-90 105 105)"/>"""
    percentage = round(fraction * 100)
    status = f"{percentage}% celu" if goal > 0 else "Ustaw cel"
    return f"""
    <div class="ct-ring-wrap">
      <svg viewBox="0 0 210 210" role="img"
           aria-label="Kalorie: {consumed:.0f} z {goal:.0f} kcal, {status}"
           width="{size}" height="{size}">
        <defs>
          <linearGradient id="ctEnergyRing" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#0d9488"/>
            <stop offset="100%" stop-color="#2563eb"/>
          </linearGradient>
        </defs>
        <circle cx="105" cy="105" r="80" fill="none" stroke="currentColor"
                stroke-opacity=".13" stroke-width="13"/>
        {ring}
        <text x="105" y="97" text-anchor="middle" class="ct-ring-main">{consumed:.0f} kcal</text>
        <text x="105" y="117" text-anchor="middle" class="ct-ring-sub">z {goal:.0f} kcal</text>
        <text x="105" y="143" text-anchor="middle" class="ct-ring-percent">{status}</text>
      </svg>
    </div>
    """


def macro_bars(summary: dict, goals: dict) -> str:
    bars = [
        ("Białko", "protein", COLORS["protein"]),
        ("Tłuszcze", "fat", COLORS["fat"]),
        ("Węglowodany", "carbs", COLORS["carbs"]),
    ]
    content = ""
    for label, key, color in bars:
        consumed, goal = float(summary.get(key, 0)), float(goals.get(key, 0))
        pct = min(100, max(0, consumed / goal * 100)) if goal > 0 else 0
        content += f"""
        <div>
          <div class="ct-macro-head">
            <span class="ct-macro-title"><span class="ct-dot" style="background:{color}"></span>{label}</span>
            <span class="ct-macro-amount">{consumed:.1f} / {goal:.0f} g</span>
          </div>
          <div class="ct-track" role="progressbar" aria-label="{label}"
               aria-valuemin="0" aria-valuemax="100" aria-valuenow="{pct:.0f}">
            <div class="ct-fill" style="width:{pct:.1f}%;background:{color}"></div>
          </div>
        </div>"""
    return f'<div class="ct-macro-progress">{content}</div>'
