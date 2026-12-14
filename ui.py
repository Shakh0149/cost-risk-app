"""
ui.py - the "Roadsight" look: brand, cards, gauges and charts.

All visual design lives here so app.py stays about the research task.
Colour rules (checked for colour-blind separation on the dark surface):
  * blue = Historical benchmark, orange = Random forest, aqua = Logistic
    regression. Always named in words too, so colour is never the only cue.
  * green / red / amber = caught / missed / false alert, always with an icon.
  * violet -> cyan gradient = brand chrome only (buttons, headers), never data.
"""
import html
import math

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

BRAND = "Roadsight"
TAGLINE = "Cost-risk intelligence for road contracts"

# Data colours (dark-surface steps) and status colours.
BENCH, RF, LR = "#338ced", "#e76624", "#00a888"
APPROACH_COLOURS = {"Historical benchmark": BENCH, "Random forest": RF,
                    "Logistic regression": LR}
GOOD, CRITICAL, WARNING = "#22c55e", "#ef4444", "#fbb315"
# Surfaces and ink.
BG, SURFACE, SURFACE_2 = "#060a18", "#0f1630", "#17203f"
INK, INK_2, GRID = "#eef1ff", "#9aa3c7", "#232c4d"
VIOLET, CYAN = "#7c5cff", "#22d3ee"

LOGO = f"""<svg viewBox="0 0 64 64" width="{{s}}" height="{{s}}" aria-hidden="true">
<defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{VIOLET}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient></defs>
<rect width="64" height="64" rx="16" fill="url(#lg)"/>
<path d="M22 54 L29 14 H35 L42 54 Z" fill="#0b1026" opacity=".9"/>
<path d="M32 18v6M32 30v6M32 42v8" stroke="#ffd34d" stroke-width="3" stroke-linecap="round"/>
<circle cx="32" cy="27" r="13" fill="none" stroke="#fff" stroke-width="3" opacity=".95"/>
<path d="M41 36 L50 45" stroke="#fff" stroke-width="4" stroke-linecap="round"/></svg>"""

CSS = f"""
<style>
@import url("https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap");
:root {{ --v:{VIOLET}; --c:{CYAN}; --ink:{INK}; --ink2:{INK_2}; --s1:{SURFACE}; --s2:{SURFACE_2}; }}
html, body, [data-testid="stAppViewContainer"], .stApp {{
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif !important;
  background:
    radial-gradient(900px 500px at 10% -10%, rgba(124,92,255,.35), transparent 60%),
    radial-gradient(800px 500px at 110% 10%, rgba(34,211,238,.22), transparent 60%),
    radial-gradient(700px 600px at 50% 120%, rgba(231,102,36,.12), transparent 60%),
    {BG} !important; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"], footer, #MainMenu {{ visibility: hidden; }}
.block-container {{ padding-top: 1.4rem !important; max-width: 760px; }}
h1, h2, h3, .rs-display {{ font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -.02em; }}
h2, h3 {{ color: var(--ink) !important; }}
p, li, label, .stMarkdown {{ color: var(--ink); }}

/* ---------- buttons, inputs, checkboxes, slider ---------- */
.stButton > button, .stDownloadButton > button {{
  border: 0 !important; border-radius: 14px !important; padding: .8rem 1.2rem !important;
  font-weight: 800 !important; color: #fff !important; letter-spacing: .01em;
  background: linear-gradient(90deg, var(--v), var(--c)) !important;
  box-shadow: 0 10px 30px -10px rgba(124,92,255,.8); transition: transform .15s, box-shadow .15s; }}
.stButton > button:hover {{ transform: translateY(-1px); box-shadow: 0 14px 36px -10px rgba(34,211,238,.8); }}
.stButton > button:disabled {{ opacity: .35; box-shadow: none; }}
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {{
  background: rgba(255,255,255,.04) !important; border: 1px solid rgba(255,255,255,.12) !important;
  border-radius: 12px !important; color: var(--ink) !important; }}
[data-testid="stSlider"] [role="slider"] {{ background: #fff !important; box-shadow: 0 0 0 6px rgba(124,92,255,.35); }}
[data-testid="stSlider"] [data-baseweb="slider"] > div > div {{ background: linear-gradient(90deg, var(--v), var(--c)) !important; }}
[data-testid="stExpander"] {{ background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.08) !important; border-radius: 14px !important; }}
[data-testid="stVerticalBlockBorderWrapper"]:has(.rs-card) {{
  background: linear-gradient(180deg, rgba(23,32,63,.95), rgba(15,22,48,.95));
  border: 1px solid rgba(255,255,255,.08) !important; border-radius: 22px !important;
  box-shadow: 0 20px 50px -25px rgba(0,0,0,.8); }}
[data-testid="stVerticalBlockBorderWrapper"]:has(.rs-card.alert) {{
  border: 1px solid rgba(251,179,21,.55) !important;
  box-shadow: 0 0 0 1px rgba(251,179,21,.15), 0 0 40px -8px rgba(251,179,21,.45); }}
[data-testid="stMetric"] {{ background: linear-gradient(180deg, var(--s2), var(--s1)); border: 1px solid rgba(255,255,255,.08);
  border-radius: 18px; padding: 14px 16px; }}
[data-testid="stMetricValue"] {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; }}

/* ---------- brand bar + hero ---------- */
.rs-bar {{ display:flex; align-items:center; justify-content:space-between; margin: 0 0 14px; }}
.rs-brand {{ display:flex; align-items:center; gap:10px; font-family:'Space Grotesk'; font-weight:700; font-size:1.25rem; color:#fff; }}
.rs-tag {{ font-size:.72rem; color: var(--ink2); font-weight:600; letter-spacing:.08em; text-transform:uppercase; }}
.rs-pill {{ font-size:.72rem; font-weight:700; color:#fff; padding:5px 10px; border-radius:999px;
  background: rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14); }}
.rs-hero {{ position:relative; overflow:hidden; border-radius: 28px; padding: 30px 26px 0;
  background: linear-gradient(140deg, #1a1450 0%, #121c48 45%, #0b2a4a 100%);
  border: 1px solid rgba(255,255,255,.10); box-shadow: 0 30px 80px -30px rgba(124,92,255,.6); }}
.rs-hero:before {{ content:""; position:absolute; inset:-40% -20% auto auto; width:360px; height:360px; border-radius:50%;
  background: radial-gradient(circle, rgba(34,211,238,.45), transparent 65%); animation: rs-float 7s ease-in-out infinite; }}
.rs-hero:after {{ content:""; position:absolute; left:-80px; top:40%; width:300px; height:300px; border-radius:50%;
  background: radial-gradient(circle, rgba(124,92,255,.5), transparent 65%); animation: rs-float 9s ease-in-out infinite reverse; }}
@keyframes rs-float {{ 50% {{ transform: translate(20px, 25px) scale(1.08); }} }}
.rs-kicker {{ position:relative; z-index:1; display:inline-flex; gap:8px; align-items:center; font-size:.75rem; font-weight:700;
  color:#d8fbff; background: rgba(34,211,238,.14); border:1px solid rgba(34,211,238,.35); padding:6px 12px; border-radius:999px; }}
.rs-dotlive {{ width:8px; height:8px; border-radius:50%; background:{CYAN}; box-shadow:0 0 0 0 rgba(34,211,238,.7); animation: rs-pulse 1.8s infinite; }}
@keyframes rs-pulse {{ 70% {{ box-shadow: 0 0 0 10px rgba(34,211,238,0); }} 100% {{ box-shadow:0 0 0 0 rgba(34,211,238,0); }} }}
.rs-h1 {{ position:relative; z-index:1; font-family:'Space Grotesk'; font-weight:700; font-size: clamp(2rem, 7vw, 3.1rem);
  line-height:1.02; letter-spacing:-.035em; color:#fff; margin: 16px 0 10px; }}
.rs-grad {{ background: linear-gradient(90deg, #b9a8ff, {CYAN}, #ffd34d); -webkit-background-clip:text; background-clip:text; color: transparent; }}
.rs-sub {{ position:relative; z-index:1; color:#c9d0f2; font-size:1rem; max-width: 520px; margin:0; }}
.rs-stats {{ position:relative; z-index:1; display:grid; grid-template-columns: repeat(3, 1fr); gap:10px; margin: 20px 0 6px; }}
.rs-stat {{ background: rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.10); border-radius:16px; padding:12px; backdrop-filter: blur(6px); }}
.rs-stat b {{ display:block; font-family:'Space Grotesk'; font-size:1.5rem; color:#fff; }}
.rs-stat span {{ font-size:.72rem; color:#aab3dc; line-height:1.25; display:block; }}
.rs-road {{ position:relative; z-index:1; display:block; width:100%; height:120px; margin-top: 8px; }}
.rs-dash {{ stroke-dasharray: 14 16; animation: rs-drive 1.2s linear infinite; }}
@keyframes rs-drive {{ to {{ stroke-dashoffset: -30; }} }}
.rs-mini {{ display:flex; align-items:center; gap:14px; border-radius:22px; padding:16px 18px; margin-bottom: 10px;
  background: linear-gradient(120deg, #1a1450, #0b2a4a); border:1px solid rgba(255,255,255,.10); }}
.rs-mini h2 {{ margin:0 !important; padding:0 !important; font-size:1.35rem !important; color:#fff !important; }}
.rs-mini p {{ margin:2px 0 0; color:#aab3dc; font-size:.85rem; }}

/* ---------- section headers, steps, key ---------- */
.rs-sec {{ display:flex; align-items:center; gap:12px; margin: 26px 0 8px; }}
.rs-num {{ width:34px; height:34px; border-radius:11px; display:grid; place-items:center; font-weight:800; color:#fff;
  background: linear-gradient(135deg, var(--v), var(--c)); box-shadow: 0 8px 20px -8px rgba(124,92,255,.9); }}
.rs-sec h3 {{ margin:0 !important; padding:0 !important; font-size:1.3rem !important; }}
.rs-sec small {{ display:block; color: var(--ink2); font-size:.82rem; }}
.rs-steps {{ display:grid; grid-template-columns: repeat(3,1fr); gap:6px; margin: 4px 0 6px; }}
.rs-step {{ height:6px; border-radius:6px; background: rgba(255,255,255,.08); }}
.rs-step.on {{ background: linear-gradient(90deg, var(--v), var(--c)); box-shadow: 0 0 14px rgba(34,211,238,.6); }}
.rs-steplab {{ display:grid; grid-template-columns: repeat(3,1fr); gap:6px; font-size:.72rem; color: var(--ink2); font-weight:700; }}
.rs-steplab .on {{ color:#fff; }}
.rs-key {{ display:grid; grid-template-columns: 1fr 1fr; gap:10px; margin: 8px 0; }}
.rs-keyc {{ border-radius:18px; padding:14px; background: linear-gradient(180deg, var(--s2), var(--s1));
  border:1px solid rgba(255,255,255,.08); position:relative; overflow:hidden; }}
.rs-keyc:before {{ content:""; position:absolute; inset:0 auto 0 0; width:4px; background: var(--k); }}
.rs-keyc b {{ display:flex; align-items:center; gap:8px; color:#fff; font-size:.95rem; }}
.rs-keyc p {{ margin:6px 0 0; color: var(--ink2); font-size:.8rem; line-height:1.4; }}
.rs-dot {{ width:12px; height:12px; border-radius:50%; flex:none; box-shadow: 0 0 12px var(--k); background: var(--k); }}

/* ---------- outcome tiles ---------- */
.rs-out {{ border-radius:20px; padding:14px; margin: 10px 0; background: linear-gradient(180deg, var(--s2), var(--s1));
  border:1px solid rgba(255,255,255,.08); }}
.rs-out-h {{ display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:10px; }}
.rs-out-h b {{ display:flex; align-items:center; gap:8px; color:#fff; }}
.rs-rate {{ font-size:.75rem; color: var(--ink2); }}
.rs-rate b {{ color:#fff; font-family:'Space Grotesk'; font-size:1rem; display:inline; }}
.rs-tiles {{ display:grid; grid-template-columns: repeat(3,1fr); gap:8px; }}
.rs-tile {{ border-radius:14px; padding:10px 12px; background: rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.06); }}
.rs-tile .n {{ font-family:'Space Grotesk'; font-size:1.7rem; font-weight:700; color:#fff; line-height:1; }}
.rs-tile .l {{ font-size:.72rem; color: var(--ink2); margin-top:4px; }}
.rs-meter {{ height:5px; border-radius:5px; background: rgba(255,255,255,.08); margin-top:8px; overflow:hidden; }}
.rs-meter i {{ display:block; height:100%; border-radius:5px; background: var(--m); box-shadow: 0 0 10px var(--m);
  animation: rs-grow .9s cubic-bezier(.2,.8,.2,1) both; transform-origin:left; }}
@keyframes rs-grow {{ from {{ transform: scaleX(0); }} }}

/* ---------- contract cards + gauges ---------- */
.rs-card-h {{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; }}
.rs-cl {{ font-family:'Space Grotesk'; font-weight:700; font-size:1.35rem; color:#fff; }}
.rs-cs {{ color: var(--ink2); font-size:.82rem; margin-top:2px; }}
.rs-badge {{ font-size:.72rem; font-weight:800; padding:6px 10px; border-radius:999px; white-space:nowrap; }}
.rs-badge.alert {{ color:#1a1200; background: linear-gradient(90deg, #ffd34d, #fbb315); box-shadow: 0 0 18px rgba(251,179,21,.6); }}
.rs-badge.calm {{ color:#bff7cf; background: rgba(34,197,94,.14); border:1px solid rgba(34,197,94,.35); }}
.rs-gauges {{ display:grid; grid-template-columns: 1fr 1fr; gap:10px; margin: 12px 0 4px; }}
.rs-g {{ border-radius:18px; padding:10px 10px 8px; text-align:center; background: rgba(255,255,255,.035);
  border:1px solid rgba(255,255,255,.06); }}
.rs-g svg {{ width:100%; max-width:190px; height:auto; display:block; margin:0 auto; }}
.rs-arc {{ animation: rs-sweep 1s cubic-bezier(.2,.8,.2,1) both; }}
@keyframes rs-sweep {{ from {{ stroke-dashoffset: 157.08; }} }}
.rs-gname {{ display:flex; align-items:center; justify-content:center; gap:6px; font-size:.78rem; color: var(--ink2); font-weight:700; }}
.rs-chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-top:10px; }}
.rs-chip {{ font-size:.72rem; color:#d6dcff; padding:5px 9px; border-radius:999px; background: rgba(255,255,255,.06);
  border:1px solid rgba(255,255,255,.08); }}
.rs-note {{ font-size:.72rem; color: var(--ink2); text-align:center; margin-top: 4px; }}

/* ---------- finish ---------- */
.rs-done {{ text-align:center; border-radius:28px; padding: 36px 22px; background: linear-gradient(140deg, #13204a, #0b2a4a);
  border:1px solid rgba(255,255,255,.1); }}
.rs-check {{ width:96px; height:96px; margin: 0 auto 14px; }}
.rs-check circle {{ stroke-dasharray: 280; stroke-dashoffset: 280; animation: rs-draw 1s ease forwards; }}
.rs-check path {{ stroke-dasharray: 60; stroke-dashoffset: 60; animation: rs-draw .6s .8s ease forwards; }}
@keyframes rs-draw {{ to {{ stroke-dashoffset: 0; }} }}
.rs-foot {{ text-align:center; color: #5d678f; font-size:.72rem; margin: 30px 0 10px; }}
</style>
"""


APP_CSS = f"""<style>
/* Phone-sized app shell for participants (centred like a phone on a laptop). */
.block-container {{ max-width: 460px !important; padding: 74px 16px 120px !important; }}
.rs-top {{ position: fixed; top: 0; left: 50%; transform: translateX(-50%); width: min(460px, 100%);
  z-index: 1000; display:flex; align-items:center; justify-content:space-between; padding: 12px 16px;
  background: rgba(6,10,24,.78); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  border-bottom: 1px solid rgba(255,255,255,.07); }}
.rs-top .rs-brand {{ font-size: 1.1rem; }}
.rs-avatar {{ width:34px; height:34px; border-radius:50%; display:grid; place-items:center; font-weight:800;
  font-size:.75rem; color:#fff; background: linear-gradient(135deg, {VIOLET}, {CYAN}); }}
/* Bottom tab bar = a styled radio group, fixed to the bottom of the screen. */
.st-key-nav {{ position: fixed !important; bottom: 0; left: 50%; transform: translateX(-50%);
  width: min(460px, 100%) !important; z-index: 1000; padding: 8px 10px calc(10px + env(safe-area-inset-bottom));
  background: rgba(10,15,34,.88); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  border-top: 1px solid rgba(255,255,255,.08); }}
.st-key-nav [data-testid="stWidgetLabel"] {{ display:none !important; }}
.st-key-nav [role="radiogroup"] {{ display:grid !important; grid-template-columns: repeat(4,1fr); gap: 4px; width:100%; }}
.st-key-nav [role="radiogroup"] > div {{ width:100%; }}
.st-key-nav [data-testid="stRadioOption"] {{ width:100%; margin:0 !important; padding: 8px 2px !important; border-radius: 16px;
  display:flex !important; justify-content:center; cursor:pointer; transition: background .2s; }}
.st-key-nav [data-testid="stRadioOption"] > div > div:first-child {{ display:none !important; }}
.st-key-nav [data-testid="stRadioOption"] > div {{ width:100%; justify-content:center; }}
.st-key-nav [data-testid="stRadioOption"] p {{ font-size: .72rem !important; font-weight: 700; color: {INK_2} !important;
  text-align:center; white-space: pre-line; line-height: 1.35; margin:0; }}
.st-key-nav [data-testid="stRadioOption"][data-selected="true"] {{
  background: linear-gradient(135deg, rgba(124,92,255,.38), rgba(34,211,238,.22)); box-shadow: inset 0 0 0 1px rgba(255,255,255,.08); }}
.st-key-nav [data-testid="stRadioOption"][data-selected="true"] p {{ color: #fff !important; }}
/* Splash screen: shows once, then fades away. */
.rs-splash {{ position: fixed; inset: 0; z-index: 2000; display:grid; place-items:center; background: {BG};
  animation: rs-splash-out .6s 1.6s ease forwards; pointer-events: none; }}
.rs-splash > div {{ text-align:center; animation: rs-pop .8s cubic-bezier(.2,.9,.2,1.2) both; }}
.rs-splash .rs-brand {{ justify-content:center; font-size: 1.8rem; margin-top: 14px; }}
@keyframes rs-splash-out {{ to {{ opacity: 0; visibility: hidden; }} }}
@keyframes rs-pop {{ from {{ transform: scale(.7); opacity: 0; }} }}
.rs-screen {{ animation: rs-in .45s ease both; }}
@keyframes rs-in {{ from {{ opacity: 0; transform: translateY(10px); }} }}
.rs-title {{ font-family:'Space Grotesk'; font-weight:700; font-size: 1.7rem; color:#fff; letter-spacing:-.02em; margin: 6px 0 2px; }}
.rs-subt {{ color: {INK_2}; font-size: .88rem; margin-bottom: 10px; }}
.rs-ring {{ display:flex; align-items:center; gap:16px; border-radius: 22px; padding: 16px;
  background: linear-gradient(140deg, #1a1450, #0b2a4a); border:1px solid rgba(255,255,255,.1); }}
.rs-ring b {{ font-family:'Space Grotesk'; color:#fff; font-size: 1.2rem; }}
.rs-ring p {{ margin: 2px 0 0; color:#aab3dc; font-size:.82rem; }}
.rs-todo {{ display:flex; align-items:center; gap:12px; padding: 14px; border-radius: 18px; margin: 8px 0;
  background: linear-gradient(180deg, {SURFACE_2}, {SURFACE}); border:1px solid rgba(255,255,255,.07); }}
.rs-todo .ic {{ width:40px; height:40px; border-radius: 12px; display:grid; place-items:center; font-size:1.2rem;
  background: rgba(255,255,255,.06); flex:none; }}
.rs-todo.done .ic {{ background: rgba(34,197,94,.18); }}
.rs-todo b {{ color:#fff; font-size:.95rem; }}
.rs-todo p {{ margin: 2px 0 0; color: {INK_2}; font-size: .78rem; }}
.rs-todo .st {{ margin-left:auto; white-space:nowrap; font-size:.72rem; font-weight:800; color: {INK_2}; }}
.rs-todo.done .st {{ color: {GOOD}; }}
.rs-thr {{ display:flex; justify-content:space-between; align-items:center; padding: 10px 14px; border-radius: 14px;
  background: rgba(124,92,255,.12); border:1px solid rgba(124,92,255,.35); color:#e3dcff; font-size:.82rem; margin: 6px 0 4px; }}
.rs-thr b {{ font-family:'Space Grotesk'; font-size: 1.1rem; color:#fff; }}
.rs-prof {{ text-align:center; padding: 22px; border-radius: 24px; background: linear-gradient(140deg, #1a1450, #0b2a4a);
  border:1px solid rgba(255,255,255,.1); }}
.rs-prof .rs-avatar {{ width:72px; height:72px; font-size:1.3rem; margin: 0 auto 10px; }}
.rs-row {{ display:flex; justify-content:space-between; padding: 12px 4px; border-bottom: 1px solid rgba(255,255,255,.06);
  font-size: .88rem; color: {INK_2}; }}
.rs-row b {{ color: #fff; font-weight: 600; text-align:right; }}
</style>"""


FUTURE_CSS = f"""<style>
@import url("https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700;800;900&family=JetBrains+Mono:wght@500;700&display=swap");
:root {{ --neon-v: {VIOLET}; --neon-c: {CYAN}; --hud: 'JetBrains Mono', monospace; --sci: 'Orbitron', 'Space Grotesk', sans-serif; }}
/* ---- living background: synthwave grid + drifting particles + scanlines ---- */
.stApp {{ background: radial-gradient(1200px 600px at 50% -10%, #1b1060 0%, transparent 60%), #03050f !important; }}
[data-testid="stAppViewContainer"] {{ background: transparent !important; position: relative; z-index: 1; }}
.stApp::before {{ content:""; position: fixed; left: -50%; right: -50%; bottom: -10vh; height: 62vh; z-index: 0; pointer-events:none;
  background-image: linear-gradient(rgba(34,211,238,.55) 1px, transparent 1px), linear-gradient(90deg, rgba(124,92,255,.55) 1px, transparent 1px);
  background-size: 44px 44px; transform: perspective(320px) rotateX(62deg); transform-origin: 50% 0;
  -webkit-mask-image: linear-gradient(to top, rgba(0,0,0,.9), transparent 85%); mask-image: linear-gradient(to top, rgba(0,0,0,.9), transparent 85%);
  animation: rs-grid 2.8s linear infinite; opacity: .35; }}
@keyframes rs-grid {{ to {{ background-position: 0 44px, 0 0; }} }}
.stApp::after {{ content:""; position: fixed; inset: 0; z-index: 0; pointer-events:none;
  background-image:
    radial-gradient(1.6px 1.6px at 12% 22%, rgba(34,211,238,.9), transparent 60%),
    radial-gradient(1.4px 1.4px at 78% 14%, rgba(185,168,255,.9), transparent 60%),
    radial-gradient(1.2px 1.2px at 64% 48%, rgba(255,255,255,.7), transparent 60%),
    radial-gradient(1.8px 1.8px at 28% 66%, rgba(34,211,238,.8), transparent 60%),
    radial-gradient(1.3px 1.3px at 88% 72%, rgba(124,92,255,.9), transparent 60%),
    radial-gradient(1.2px 1.2px at 44% 9%, rgba(255,255,255,.6), transparent 60%),
    repeating-linear-gradient(0deg, rgba(255,255,255,.025) 0 1px, transparent 1px 3px);
  animation: rs-drift 18s ease-in-out infinite alternate; }}
@keyframes rs-drift {{ to {{ transform: translateY(-24px) translateX(10px); }} }}
/* ---- type: sci-fi display + HUD mono ---- */
h1, h2, h3, .rs-h1, .rs-title, .rs-cl, .rs-brand, .rs-stat b, .rs-tile .n, .rs-ring b, [data-testid="stMetricValue"] {{
  font-family: var(--sci) !important; letter-spacing: .02em !important; }}
.rs-h1 {{ font-weight: 800 !important; font-size: clamp(1.7rem, 6.4vw, 2.6rem) !important; line-height: 1.12 !important;
  text-shadow: 0 0 24px rgba(124,92,255,.55); }}
.rs-title {{ font-size: 1.35rem !important; text-transform: uppercase; text-shadow: 0 0 18px rgba(34,211,238,.45); }}
.rs-tag, .rs-kicker, .rs-subt, .rs-note, .rs-step, .rs-steplab, .rs-todo .st, .rs-badge, .rs-rate, .rs-tile .l, .rs-chip, .rs-pill, .rs-thr span {{
  font-family: var(--hud) !important; }}
.rs-subt, .rs-note {{ letter-spacing: .01em; font-size: .76rem !important; line-height: 1.5; }}
.rs-tile .l {{ font-size: .64rem !important; white-space: nowrap; }}
.rs-gname {{ font-size: .74rem !important; }}
.rs-rate {{ font-size: .66rem !important; }}
/* ---- glass + neon edges ---- */
.rs-hero, .rs-mini, .rs-ring, .rs-prof, .rs-done, .rs-out, .rs-keyc, .rs-todo, .rs-stat, .rs-g, .rs-tile, [data-testid="stMetric"] {{
  background: linear-gradient(160deg, rgba(255,255,255,.07), rgba(255,255,255,.015)) !important;
  backdrop-filter: blur(14px) saturate(140%); -webkit-backdrop-filter: blur(14px) saturate(140%);
  border: 1px solid rgba(140,200,255,.16) !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.08), 0 0 0 1px rgba(124,92,255,.06), 0 18px 50px -24px rgba(34,211,238,.35) !important; }}
.rs-hero {{ background: linear-gradient(150deg, rgba(60,40,180,.45), rgba(10,40,80,.35)) !important; }}
.rs-hero::before, .rs-hero::after {{ display:none; }}
.rs-hero {{ animation: rs-herog 4s ease-in-out infinite; }}
@keyframes rs-herog {{ 50% {{ box-shadow: inset 0 1px 0 rgba(255,255,255,.1), 0 0 0 1px rgba(34,211,238,.35), 0 0 60px -10px rgba(34,211,238,.55) !important; border-color: rgba(34,211,238,.45) !important; }} }}
[data-testid="stVerticalBlockBorderWrapper"]:has(.rs-card) {{
  background: linear-gradient(160deg, rgba(255,255,255,.06), rgba(255,255,255,.01)) !important;
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  border: 1px solid rgba(140,200,255,.18) !important; border-radius: 24px !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.08), 0 0 30px -12px rgba(34,211,238,.45) !important; }}
[data-testid="stVerticalBlockBorderWrapper"]:has(.rs-card.alert) {{
  border: 1px solid rgba(255,0,170,.55) !important;
  box-shadow: 0 0 0 1px rgba(255,0,170,.2), 0 0 38px -6px rgba(255,0,170,.55), inset 0 0 30px -18px rgba(255,0,170,.6) !important;
  animation: rs-alertpulse 2.4s ease-in-out infinite; }}
@keyframes rs-alertpulse {{ 50% {{ box-shadow: 0 0 0 1px rgba(255,0,170,.35), 0 0 54px -4px rgba(255,0,170,.7), inset 0 0 36px -16px rgba(255,0,170,.7); }} }}
.rs-badge.alert {{ color:#fff !important; background: linear-gradient(90deg, #ff00aa, #ff5f6d) !important;
  box-shadow: 0 0 18px rgba(255,0,170,.8) !important; letter-spacing: .08em; }}
.rs-badge.calm {{ letter-spacing: .06em; }}
/* ---- neon buttons with a shimmer sweep ---- */
.stButton > button, .stDownloadButton > button {{ position: relative; overflow: hidden; text-transform: uppercase;
  font-family: var(--sci) !important; font-size: .8rem !important; letter-spacing: .12em !important;
  background: linear-gradient(90deg, rgba(124,92,255,.95), rgba(34,211,238,.95)) !important;
  box-shadow: 0 0 22px rgba(124,92,255,.65), 0 0 2px rgba(255,255,255,.8) inset !important; }}
.stButton > button::after {{ content:""; position:absolute; top:0; left:-60%; width:40%; height:100%;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,.55), transparent); animation: rs-shine 3.2s ease-in-out infinite; }}
@keyframes rs-shine {{ 60%, 100% {{ left: 130%; }} }}
.stButton > button:active {{ transform: scale(.97); }}
.stButton > button:disabled::after {{ display:none; }}
/* ---- inputs glow on focus ---- */
[data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus {{
  box-shadow: 0 0 0 1px {CYAN}, 0 0 18px rgba(34,211,238,.5) !important; }}
/* ---- top bar + tab bar: glass with neon line ---- */
.rs-top {{ background: rgba(3,5,15,.55) !important; border-bottom: 1px solid transparent !important;
  border-image: linear-gradient(90deg, transparent, {CYAN}, {VIOLET}, transparent) 1 !important; }}
.rs-avatar {{ box-shadow: 0 0 16px rgba(34,211,238,.7); font-family: var(--hud); }}
.st-key-nav {{ background: rgba(3,5,15,.6) !important; border-top: 1px solid transparent !important;
  border-image: linear-gradient(90deg, transparent, {VIOLET}, {CYAN}, transparent) 1 !important; }}
.st-key-nav [data-testid="stRadioOption"] p {{ font-family: var(--hud) !important; letter-spacing: .04em; text-transform: uppercase; font-size: .62rem !important; }}
.st-key-nav [data-testid="stRadioOption"][data-selected="true"] {{ background: rgba(34,211,238,.10) !important;
  box-shadow: inset 0 0 0 1px rgba(34,211,238,.45), 0 0 18px rgba(34,211,238,.35) !important; }}
.st-key-nav [data-testid="stRadioOption"][data-selected="true"] p {{ text-shadow: 0 0 10px {CYAN}; }}
/* ---- HUD details ---- */
.rs-kicker {{ text-transform: uppercase; letter-spacing: .12em; font-size: .66rem !important; }}
.rs-num {{ font-family: var(--sci); box-shadow: 0 0 18px rgba(34,211,238,.7) !important; }}
.rs-meter i {{ box-shadow: 0 0 12px var(--m), 0 0 2px #fff; }}
.rs-tile .n {{ text-shadow: 0 0 14px rgba(255,255,255,.35); }}
.rs-cl {{ text-shadow: 0 0 14px rgba(34,211,238,.5); }}
.rs-chip {{ border-color: rgba(34,211,238,.25) !important; background: rgba(34,211,238,.06) !important; }}
.rs-g {{ position: relative; overflow: hidden; }}
.rs-g::after {{ content:""; position:absolute; left:0; right:0; height: 40%; top:-40%; pointer-events:none;
  background: linear-gradient(180deg, transparent, rgba(34,211,238,.12), transparent); animation: rs-scan 3.6s linear infinite; }}
@keyframes rs-scan {{ to {{ top: 110%; }} }}
.rs-ring-spin {{ transform-origin: 60px 62px; animation: rs-rot 12s linear infinite; }}
@keyframes rs-rot {{ to {{ transform: rotate(360deg); }} }}
/* ---- splash: boot sequence ---- */
.rs-splash {{ background: radial-gradient(600px 400px at 50% 45%, #170d55, #03050f 70%) !important;
  animation: rs-splash-out .7s 2.3s ease forwards !important; }}
.rs-boot {{ position: relative; width: 190px; height: 190px; margin: 0 auto; display:grid; place-items:center; }}
.rs-boot svg.ring {{ position:absolute; inset:0; animation: rs-rot 2.4s linear infinite; }}
.rs-boot svg.ring2 {{ position:absolute; inset:16px; animation: rs-rot 3.6s linear infinite reverse; }}
.rs-boot .logo {{ filter: drop-shadow(0 0 18px rgba(34,211,238,.9)); animation: rs-flicker 2.2s steps(1) both; }}
@keyframes rs-flicker {{ 0% {{ opacity:0 }} 10% {{ opacity:1 }} 14% {{ opacity:.2 }} 18% {{ opacity:1 }} 40% {{ opacity:.6 }} 44%, 100% {{ opacity:1 }} }}
.rs-load {{ width: 220px; height: 3px; margin: 18px auto 8px; background: rgba(255,255,255,.1); border-radius: 3px; overflow:hidden; }}
.rs-load i {{ display:block; height:100%; background: linear-gradient(90deg, {VIOLET}, {CYAN}); box-shadow: 0 0 12px {CYAN};
  animation: rs-loadbar 2.1s cubic-bezier(.6,.1,.2,1) both; }}
@keyframes rs-loadbar {{ from {{ width: 0 }} to {{ width: 100% }} }}
.rs-bootline {{ font-family: var(--hud); font-size: .68rem; color: #8fe9ff; letter-spacing: .14em; text-transform: uppercase; }}
.rs-splash .rs-brand {{ font-family: var(--sci) !important; letter-spacing: .18em !important; font-size: 1.6rem !important;
  text-shadow: 0 0 22px rgba(34,211,238,.8); }}
@media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation: none !important; }} }}
</style>"""


def inject_css(app_shell=False):
    st.html(CSS.replace("\n\n", "\n"))
    if app_shell:
        st.html(APP_CSS)
    st.html(FUTURE_CSS)


def _h(s):
    return html.escape(str(s))


def brand_bar(right=""):
    st.markdown(f'<div class="rs-bar"><div class="rs-brand">{LOGO.format(s=34)}'
                f'<div>{BRAND}<div class="rs-tag">{TAGLINE}</div></div></div>'
                f'{f"<span class=rs-pill>{_h(right)}</span>" if right else ""}</div>',
                unsafe_allow_html=True)


ROAD = f"""<svg class="rs-road" viewBox="0 0 600 120" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
<defs><linearGradient id="rg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b2552"/>
<stop offset="1" stop-color="#0a1130"/></linearGradient></defs>
<path d="M250 0 H350 L600 120 H0 Z" fill="url(#rg)"/>
<path d="M300 0 V120" stroke="#ffd34d" stroke-width="4" class="rs-dash"/>
<path d="M255 0 L10 120 M345 0 L590 120" stroke="rgba(255,255,255,.25)" stroke-width="2"/>
<circle cx="420" cy="60" r="10" fill="{GOOD}" opacity=".9"/><circle cx="470" cy="85" r="10" fill="{WARNING}" opacity=".9"/>
<circle cx="170" cy="70" r="10" fill="{CRITICAL}" opacity=".9"/></svg>"""


def landing(n_test, n_contracts):
    """Big first screen: the product pitch, then the consent form below it."""
    top_bar()
    st.markdown(
        f'<div class="rs-hero"><span class="rs-kicker"><span class="rs-dotlive"></span>'
        f'AI vs history · head to head</span>'
        f'<div class="rs-h1">Spot cost overruns <span class="rs-grad">before the contract is signed.</span></div>'
        f'<p class="rs-sub">Two risk engines score every road contract at award: the historical '
        f'benchmark and a random forest. You decide which ones get a closer look.</p>'
        f'<div class="rs-stats"><div class="rs-stat"><b>{n_test}</b><span>contracts back-tested</span></div>'
        f'<div class="rs-stat"><b>2</b><span>risk engines</span></div>'
        f'<div class="rs-stat"><b>~20</b><span>minutes</span></div></div>{ROAD}</div>',
        unsafe_allow_html=True)
    section(0, "Join the study", f"Review {n_contracts} contracts and flag the riskiest. "
            "Use the participant ID you were given, not your name.")


def mini_header(title, sub):
    brand_bar()
    st.markdown(f'<div class="rs-mini">{LOGO.format(s=46)}<div><h2>{_h(title)}</h2>'
                f'<p>{_h(sub)}</p></div></div>', unsafe_allow_html=True)


def section(num, title, sub=""):
    badge = f'<div class="rs-num">{num}</div>' if num else f'<div class="rs-num">★</div>'
    st.markdown(f'<div class="rs-sec">{badge}<div><h3>{_h(title)}</h3>'
                f'{f"<small>{_h(sub)}</small>" if sub else ""}</div></div>',
                unsafe_allow_html=True)


def steps(current):
    names = ["Threshold", "Review", "Submit"]
    bars = "".join(f'<div class="rs-step {"on" if i <= current else ""}"></div>' for i in (1, 2, 3))
    labs = "".join(f'<div class="{"on" if i == current else ""}">{i} · {n}</div>'
                   for i, n in enumerate(names, 1))
    st.markdown(f'<div class="rs-steps">{bars}</div><div class="rs-steplab">{labs}</div>',
                unsafe_allow_html=True)


def approach_key():
    st.markdown(
        f'<div class="rs-key"><div class="rs-keyc" style="--k:{BENCH}"><b><span class="rs-dot"></span>'
        f'Historical benchmark</b><p>How often past contracts of the same scheme type and value '
        f'band overran.</p></div><div class="rs-keyc" style="--k:{RF}"><b><span class="rs-dot"></span>'
        f'Random forest</b><p>Machine-learning model reading every award-stage detail at once.'
        f'</p></div></div>', unsafe_allow_html=True)


def outcome_tiles(name, colour, counts):
    total = counts["caught"] + counts["missed"]
    rate = counts["caught"] / total if total else 0
    tiles = [("✅ Caught", counts["caught"], GOOD, counts["caught"] / max(total, 1)),
             ("❌ Missed", counts["missed"], CRITICAL, counts["missed"] / max(total, 1)),
             ("⚠️ False alerts", counts["false_alerts"], WARNING,
              min(counts["false_alerts"] / max(total, 1), 1))]
    body = "".join(f'<div class="rs-tile"><div class="n">{n}</div><div class="l">{lab}</div>'
                   f'<div class="rs-meter" style="--m:{c}"><i style="width:{w * 100:.0f}%"></i></div></div>'
                   for lab, n, c, w in tiles)
    st.markdown(f'<div class="rs-out"><div class="rs-out-h"><b><span class="rs-dot" style="--k:{colour}">'
                f'</span>{_h(name)}</b><span class="rs-rate">catches <b>{rate:.0%}</b> of overruns'
                f'</span></div><div class="rs-tiles">{body}</div></div>', unsafe_allow_html=True)


def gauge(name, colour, risk, threshold):
    """Holographic semicircle gauge: neon arc = risk, white tick = the
    participant's threshold, with tick marks, a rotating outer ring and a scan line."""
    arc = math.pi * 50
    off = arc * (1 - risk)
    a = math.pi * threshold
    x1, y1 = 60 - 36 * math.cos(a), 62 - 36 * math.sin(a)
    x2, y2 = 60 - 60 * math.cos(a), 62 - 60 * math.sin(a)
    above = risk >= threshold
    gid = "g" + "".join(ch for ch in name if ch.isalpha())[:4]
    ticks = "".join(
        f'<line x1="{60 - 41 * math.cos(math.pi * k / 20):.1f}" y1="{62 - 41 * math.sin(math.pi * k / 20):.1f}" '
        f'x2="{60 - (44 if k % 5 else 46) * math.cos(math.pi * k / 20):.1f}" '
        f'y2="{62 - (44 if k % 5 else 46) * math.sin(math.pi * k / 20):.1f}" '
        f'stroke="rgba(180,220,255,{.55 if k % 5 == 0 else .22})" stroke-width="1"/>' for k in range(21))
    flag = (f'<text x="60" y="81" text-anchor="middle" font-family="JetBrains Mono" font-size="7.5" '
            f'font-weight="700" letter-spacing="1" fill="#ff4fc3">▲ ABOVE THRESHOLD</text>' if above else
            f'<text x="60" y="81" text-anchor="middle" font-family="JetBrains Mono" font-size="7.5" '
            f'letter-spacing="1" fill="{INK_2}">BELOW THRESHOLD</text>')
    return (f'<div class="rs-g"><svg viewBox="0 0 120 86" role="img" aria-label="{_h(name)} risk {risk:.0%}">'
            f'<defs><filter id="{gid}" x="-50%" y="-50%" width="200%" height="200%">'
            f'<feGaussianBlur stdDeviation="{3 if above else 1.8}" result="b"/><feMerge><feMergeNode in="b"/>'
            f'<feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<linearGradient id="{gid}l" x1="0" x2="1"><stop offset="0" stop-color="{colour}" stop-opacity=".55"/>'
            f'<stop offset="1" stop-color="{colour}"/></linearGradient></defs>'
            f'<g class="rs-ring-spin"><path d="M4 62 A56 56 0 0 1 116 62" fill="none" stroke="{colour}" '
            f'stroke-opacity=".35" stroke-width="1" stroke-dasharray="2 5"/></g>'
            f'<path d="M10 62 A50 50 0 0 1 110 62" fill="none" stroke="rgba(255,255,255,.07)" '
            f'stroke-width="8" stroke-linecap="round"/>{ticks}'
            f'<path class="rs-arc" d="M10 62 A50 50 0 0 1 110 62" fill="none" stroke="url(#{gid}l)" '
            f'stroke-width="8" stroke-linecap="round" stroke-dasharray="{arc:.2f}" '
            f'stroke-dashoffset="{off:.2f}" filter="url(#{gid})"/>'
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#fff" '
            f'stroke-width="2" stroke-linecap="round" filter="url(#{gid})"/>'
            f'<text x="60" y="58" text-anchor="middle" font-family="Orbitron" font-size="19" '
            f'font-weight="800" fill="#fff" style="filter:drop-shadow(0 0 6px {colour})">{risk:.0%}</text>'
            f'{flag}</svg><div class="rs-gname"><span class="rs-dot" style="--k:{colour};width:9px;height:9px">'
            f'</span>{_h(name)}</div></div>')


def contract_card_html(label, scheme, budget, bench, rf, threshold, details=None):
    alert = bench >= threshold or rf >= threshold
    badge = ('<span class="rs-badge alert">⚠️ ALERT</span>' if alert
             else '<span class="rs-badge calm">✓ Below threshold</span>')
    chips = "".join(f'<span class="rs-chip">{_h(c)}</span>' for c in (details or []))
    return (f'<div class="rs-card {"alert" if alert else ""}"><div class="rs-card-h"><div>'
            f'<div class="rs-cl">{_h(label)}</div><div class="rs-cs">{_h(scheme)} · '
            f'£{budget:.1f}m award budget</div></div>{badge}</div>'
            f'<div class="rs-gauges">{gauge("Historical benchmark", BENCH, bench, threshold)}'
            f'{gauge("Random forest", RF, rf, threshold)}</div>'
            f'<div class="rs-note">White tick = your alert threshold ({threshold:.0%})</div>'
            f'{f"<div class=rs-chips>{chips}</div>" if chips else ""}</div>')


def done_screen():
    st.markdown(
        f'<div class="rs-done"><svg class="rs-check" viewBox="0 0 100 100">'
        f'<circle cx="50" cy="50" r="44" fill="none" stroke="{GOOD}" stroke-width="6"/>'
        f'<path d="M30 52 L45 66 L72 38" fill="none" stroke="#fff" stroke-width="7" '
        f'stroke-linecap="round" stroke-linejoin="round"/></svg>'
        f'<div class="rs-h1" style="font-size:2rem;margin:6px 0">Choices saved.</div>'
        f'<p class="rs-sub" style="margin:0 auto">Your flags and reasons have been sent to the researcher.</p></div>',
        unsafe_allow_html=True)


def footer():
    st.markdown(f'<div class="rs-foot">{BRAND} · research prototype for an MSc dissertation · '
                f'no names or contact details collected</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ charts
def _base(chart, height):
    return (chart.properties(height=height, background="transparent")
            .configure_axis(labelColor=INK_2, titleColor=INK_2, gridColor=GRID, domainColor="#3a456f",
                            tickColor="#3a456f", labelFontSize=12, titleFontSize=12,
                            labelFont="Plus Jakarta Sans", titleFont="Plus Jakarta Sans")
            .configure_legend(labelColor=INK, titleColor=INK_2, orient="top", labelFontSize=12,
                              labelFont="Plus Jakarta Sans")
            .configure_header(labelColor=INK, labelFont="Plus Jakarta Sans")
            .configure_text(font="Plus Jakarta Sans")
            .configure_view(stroke=None))


def _colour(domain):
    return alt.Scale(domain=domain, range=[APPROACH_COLOURS[d] for d in domain])


def auc_interval_chart(rows):
    df = pd.DataFrame(rows)
    dom = list(df["approach"])
    y = alt.Y("approach:N", title=None, sort=dom, axis=alt.Axis(labelLimit=200))
    xs = alt.Scale(domain=[0.4, 1.0])
    rule = alt.Chart(df).mark_rule(strokeWidth=4, strokeCap="round").encode(
        x=alt.X("lo:Q", title="AUC (0.5 = guessing, 1 = perfect)", scale=xs), x2="hi:Q", y=y,
        color=alt.Color("approach:N", scale=_colour(dom), legend=None))
    dot = alt.Chart(df).mark_circle(size=220, stroke=SURFACE, strokeWidth=3, opacity=1).encode(
        x=alt.X("auc:Q", scale=xs), y=y,
        color=alt.Color("approach:N", scale=_colour(dom), legend=None),
        tooltip=[alt.Tooltip("approach:N", title="Approach"),
                 alt.Tooltip("auc:Q", format=".3f", title="AUC"),
                 alt.Tooltip("lo:Q", format=".3f", title="95% CI low"),
                 alt.Tooltip("hi:Q", format=".3f", title="95% CI high")])
    text = alt.Chart(df).mark_text(dy=-18, color=INK, fontSize=13, fontWeight="bold").encode(
        x=alt.X("auc:Q", scale=xs), y=y, text=alt.Text("auc:Q", format=".2f"))
    guess = alt.Chart(pd.DataFrame({"x": [0.5]})).mark_rule(
        strokeDash=[4, 4], color="#4a5480").encode(x=alt.X("x:Q", scale=xs))
    return _base(guess + rule + dot + text, 70 * len(df) + 40)


def matched_rate_chart(rows):
    df = pd.DataFrame(rows).melt("approach", var_name="outcome", value_name="contracts")
    dom = list(dict.fromkeys(df["approach"]))
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=6, height=18).encode(
        y=alt.Y("approach:N", title=None, sort=dom, axis=None),
        x=alt.X("contracts:Q", title="Contracts"),
        row=alt.Row("outcome:N", title=None, sort=["Caught", "Missed", "False alerts"],
                    header=alt.Header(labelColor=INK, labelFontWeight="bold", labelAngle=0,
                                      labelAlign="left", labelAnchor="start", labelFontSize=13)),
        color=alt.Color("approach:N", scale=_colour(dom), title=None),
        tooltip=["approach", "outcome", "contracts"])
    return (bars.properties(height=48, background="transparent")
            .configure_axis(labelColor=INK_2, titleColor=INK_2, gridColor=GRID, domainColor="#3a456f")
            .configure_legend(orient="top", labelColor=INK)
            .configure_view(stroke=None))


def calibration_chart(cal):
    cal = cal.assign(approach=cal["approach"].map(
        {"benchmark": "Historical benchmark", "random_forest": "Random forest"}))
    dom = ["Historical benchmark", "Random forest"]
    diag = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(
        strokeDash=[4, 4], color="#4a5480").encode(x="x:Q", y="y:Q")
    enc = dict(x=alt.X("mean_predicted:Q", title="Average predicted risk",
                       axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
               y=alt.Y("actual_overrun_rate:Q", title="Actual overrun rate",
                       axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
               color=alt.Color("approach:N", scale=_colour(dom), title=None))
    line = alt.Chart(cal).mark_line(strokeWidth=2.5).encode(**enc)
    pts = alt.Chart(cal).mark_circle(size=110, stroke=SURFACE, strokeWidth=2, opacity=1).encode(
        **enc, tooltip=[alt.Tooltip("approach:N", title="Approach"),
                        alt.Tooltip("band:N", title="Risk band"),
                        alt.Tooltip("contracts:Q", title="Contracts"),
                        alt.Tooltip("mean_predicted:Q", format=".0%", title="Predicted"),
                        alt.Tooltip("actual_overrun_rate:Q", format=".0%", title="Actual")])
    return _base(diag + line + pts, 320)


def sensitivity_chart(sens):
    sens = sens.dropna(subset=["auc"])
    dom = [a for a in APPROACH_COLOURS if a in set(sens["approach"])]
    order = list(dict.fromkeys(sens["scenario"]))
    pts = alt.Chart(sens).mark_point(size=150, filled=True, opacity=1, stroke=SURFACE,
                                     strokeWidth=1.5).encode(
        y=alt.Y("scenario:N", title=None, sort=order, axis=alt.Axis(labelLimit=260)),
        x=alt.X("auc:Q", title="AUC on later contracts", scale=alt.Scale(zero=False)),
        color=alt.Color("approach:N", scale=_colour(dom), title=None),
        shape=alt.Shape("approach:N", scale=alt.Scale(domain=dom,
                        range=["circle", "square", "triangle-up"]), title=None),
        tooltip=["scenario", "approach", alt.Tooltip("auc:Q", format=".3f"),
                 "caught", "missed", "false_alerts"])
    return _base(pts, 42 * len(order) + 30)


FIELD_NAMES = {"scheme_type": "Scheme type", "design_stage_at_award": "Design stage at award",
               "ground_risk_rating": "Ground risk", "region": "Region",
               "utilities_diversions": "Utilities diversions",
               "procurement_route": "Procurement route",
               "planned_duration_months": "Planned duration", "award_budget_gbp_m": "Award budget",
               "value_band": "Value band"}


def importance_chart(imp):
    imp = imp.sort_values("auc_drop_mean", ascending=False)
    imp = imp.assign(field=imp["field"].map(lambda f: FIELD_NAMES.get(f, f)))
    bars = alt.Chart(imp).mark_bar(color=RF, cornerRadiusEnd=6, height=16).encode(
        y=alt.Y("field:N", title=None, sort=list(imp["field"]), axis=alt.Axis(labelLimit=220)),
        x=alt.X("auc_drop_mean:Q", title="Drop in AUC when the field is shuffled"),
        tooltip=[alt.Tooltip("field:N", title="Field"),
                 alt.Tooltip("auc_drop_mean:Q", format=".3f", title="Mean drop"),
                 alt.Tooltip("auc_drop_sd:Q", format=".3f", title="SD")])
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#4a5480").encode(x="x:Q")
    return _base(zero + bars, 30 * len(imp) + 30)


def flag_count_chart(log):
    counts = (pd.Series([lab for s in log["flagged_labels"].dropna() for lab in str(s).split(";")])
              .value_counts().rename_axis("contract").reset_index(name="times flagged"))
    bars = alt.Chart(counts).mark_bar(cornerRadiusEnd=6, height=16, color=alt.Gradient(
        gradient="linear", x1=0, x2=1, y1=0, y2=0,
        stops=[alt.GradientStop(color=VIOLET, offset=0), alt.GradientStop(color=CYAN, offset=1)])
    ).encode(
        y=alt.Y("contract:N", title=None, sort="-x", axis=alt.Axis(labelOverlap=False)),
        x=alt.X("times flagged:Q", title="Times flagged by participants"),
        tooltip=["contract", "times flagged"])
    return _base(bars, 32 * len(counts) + 30)


def sample_banner():
    st.markdown('<div style="display:flex;gap:8px;align-items:center;font-size:.78rem;color:#ffe7a3;'
                'background:rgba(251,179,21,.10);border:1px solid rgba(251,179,21,.35);'
                'padding:8px 12px;border-radius:12px;margin-bottom:12px">🧪 <span><b>Sample data '
                'only.</b> Every contract and figure here is synthetic, not real National Highways '
                'data.</span></div>', unsafe_allow_html=True)


# ------------------------------------------------------------ app-shell pieces
def splash():
    ring = (f'<svg class="ring" viewBox="0 0 190 190"><circle cx="95" cy="95" r="90" fill="none" '
            f'stroke="{CYAN}" stroke-width="2" stroke-dasharray="40 18 6 18" opacity=".9"/></svg>'
            f'<svg class="ring2" viewBox="0 0 158 158"><circle cx="79" cy="79" r="74" fill="none" '
            f'stroke="{VIOLET}" stroke-width="2" stroke-dasharray="3 9" opacity=".9"/></svg>')
    st.markdown(f'<div class="rs-splash"><div><div class="rs-boot">{ring}<div class="logo">'
                f'{LOGO.format(s=92)}</div></div><div class="rs-brand">{BRAND.upper()}</div>'
                f'<div class="rs-load"><i></i></div><div class="rs-bootline">Initialising risk '
                f'engines…</div></div></div>', unsafe_allow_html=True)


def top_bar(initials=""):
    av = f'<div class="rs-avatar">{_h(initials)}</div>' if initials else '<span class="rs-pill">Study</span>'
    st.markdown(f'<div class="rs-top"><div class="rs-brand">{LOGO.format(s=30)}{BRAND}</div>{av}</div>',
                unsafe_allow_html=True)


def screen_title(title, sub=""):
    st.markdown(f'<div class="rs-screen"><div class="rs-title">{_h(title)}</div>'
                f'{f"<div class=rs-subt>{_h(sub)}</div>" if sub else ""}</div>', unsafe_allow_html=True)


def progress_ring(done, total, pid):
    frac = done / total if total else 0
    circ = 2 * math.pi * 30
    st.markdown(
        f'<div class="rs-ring rs-screen"><svg width="84" height="84" viewBox="0 0 84 84">'
        f'<defs><linearGradient id="pr" x1="0" x2="1"><stop offset="0" stop-color="{VIOLET}"/>'
        f'<stop offset="1" stop-color="{CYAN}"/></linearGradient></defs>'
        f'<circle cx="42" cy="42" r="30" fill="none" stroke="rgba(255,255,255,.1)" stroke-width="9"/>'
        f'<circle cx="42" cy="42" r="30" fill="none" stroke="url(#pr)" stroke-width="9" stroke-linecap="round"'
        f' stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * (1 - frac):.1f}" transform="rotate(-90 42 42)"/>'
        f'<text x="42" y="48" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="18" '
        f'fill="#fff">{done}/{total}</text></svg><div><b>Welcome, {_h(pid)}</b>'
        f'<p>{done} of {total} contracts flagged for closer review.</p></div></div>',
        unsafe_allow_html=True)


def todo(icon, title, sub, done):
    st.markdown(f'<div class="rs-todo {"done" if done else ""}"><div class="ic">{icon}</div><div>'
                f'<b>{_h(title)}</b><p>{_h(sub)}</p></div><span class="st">{"✓ DONE" if done else "TO DO"}'
                f'</span></div>', unsafe_allow_html=True)


def threshold_chip(threshold):
    st.markdown(f'<div class="rs-thr"><span>🎚️ Your alert threshold</span><b>{threshold:.0%}</b></div>',
                unsafe_allow_html=True)


def profile_card(pid, rows):
    body = "".join(f'<div class="rs-row"><span>{_h(k)}</span><b>{_h(v)}</b></div>' for k, v in rows)
    st.markdown(f'<div class="rs-prof rs-screen"><div class="rs-avatar">{_h(pid[:3])}</div>'
                f'<div class="rs-title" style="font-size:1.3rem">{_h(pid)}</div>'
                f'<div class="rs-subt">Study participant</div></div><div style="margin-top:8px">{body}</div>',
                unsafe_allow_html=True)


def scroll_to_top():
    """Like a real app, each new screen opens at the top (runs a tiny script)."""
    components.html("<script>const d = window.parent.document;"
                    "const m = d.querySelector('[data-testid=stMain]');"
                    "if (m) m.scrollTo({top: 0}); window.parent.scrollTo({top: 0});</script>",
                    height=0)
