"""
consent.py - the research ethics and informed consent screen, the
"declined" screen and the post-participation debrief.

Participants see the consent screen before anything else. They cannot reach
the prototype until both consent boxes are ticked and they press
"I Consent — Launch Prototype".

Nothing on this screen is saved. Ticking the boxes only unlocks the
prototype for this browser session; no consent record, timestamp,
analytics or tracking is added. The signed university Participant Consent
Form remains the formal consent record.

The two source documents live in assets/ethics/: the PDFs (offered as
downloads) and Markdown copies of the same text (shown in expandable
sections, so participants on a phone can read them without downloading).
Update both together if the documents change.
"""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).parent / "assets"
LOGO_PNG = ASSETS / "uob_mark.png"
ETHICS = ASSETS / "ethics"

UNIVERSITY = "University of Bedfordshire"
SUPERVISOR = "Dr Mahvish Zahara"
PROGRAMME = "MSc Project Management with Data Analytics"

DOCS = [  # (title shown, Markdown copy, PDF to download)
    ("Participant Information Sheet", "information_sheet.md", "Participant_Information_Sheet.pdf"),
    ("Participant Consent Form", "consent_form.md", "Participant_Consent_Form.pdf"),
]

# The two mandatory consent statements, in the researcher's own words.
CONSENT_1 = ("I understand that this is an experimental academic prototype, not a professional "
             "advisory service, and I voluntarily consent to participate in this research.")
CONSENT_2 = ("I confirm that I have read and understood the Participant Information Sheet and "
             "Consent Form, including the purpose of the research, my rights as a participant, "
             "and the information regarding data privacy.")

CSS = """
<style>
.ec-head { display:flex; align-items:center; gap:14px; margin:4px 0 18px; }
.ec-logo { background:#fff; border-radius:14px; padding:8px 10px; display:flex;
  align-items:center; justify-content:center; flex:0 0 auto; }
.ec-logo img { height:38px; width:auto; display:block; }
.ec-uni { font-weight:700; color:#eef1ff; font-size:1rem; line-height:1.2; }
.ec-uni small { display:block; font-weight:500; color:#9aa3c7; font-size:.8rem; margin-top:2px; }
.ec-h1 { font-family:'Space Grotesk',sans-serif; font-size:1.7rem; font-weight:700;
  color:#fff; letter-spacing:-.02em; margin:0 0 8px; }
.ec-p { color:#c9d0f2; font-size:.95rem; line-height:1.55; margin:0 0 8px; }
.ec-box { border:1px solid rgba(251,179,21,.45); background:rgba(251,179,21,.08);
  border-radius:14px; padding:12px 16px; margin:14px 0; }
.ec-box h4 { margin:0 0 6px; color:#ffe7a3 !important; font-size:.95rem; }
.ec-box ul { margin:0; padding-left:1.1rem; }
.ec-box li { color:#eef1ff; font-size:.88rem; line-height:1.5; margin:3px 0; }
.ec-label { font-weight:700; color:#eef1ff; font-size:.95rem; margin:16px 0 6px; }
/* Secondary actions (decline, downloads, leave) are outlined, so the only
   filled button is the consent one. */
.st-key-consent_decline button, .st-key-declined_back button, .st-key-end_early button,
[class*="st-key-dl_"] button { background:transparent !important;
  border:1px solid rgba(238,241,255,.45) !important; box-shadow:none !important;
  color:#eef1ff !important; }
.ec-contact { border-top:1px solid rgba(255,255,255,.12); margin-top:22px; padding-top:12px;
  color:#9aa3c7; font-size:.8rem; line-height:1.5; }
</style>
"""


@lru_cache(maxsize=None)
def _logo_data_uri():
    return "data:image/png;base64," + base64.b64encode(LOGO_PNG.read_bytes()).decode()


def inject_css():
    st.html(CSS)


def _header():
    st.markdown(
        f'<div class="ec-head"><div class="ec-logo"><img src="{_logo_data_uri()}" '
        f'alt="{UNIVERSITY} logo"></div><div class="ec-uni">{UNIVERSITY}'
        f'<small>{PROGRAMME} · Dissertation research</small></div></div>',
        unsafe_allow_html=True)


def _documents():
    st.markdown('<div class="ec-label">Research documents</div>', unsafe_allow_html=True)
    for title, md, pdf in DOCS:
        with st.expander(f"📄 {title}"):
            st.markdown((ETHICS / md).read_text(encoding="utf-8"))
            st.download_button(f"Download {title} (PDF)", (ETHICS / pdf).read_bytes(),
                               file_name=pdf, mime="application/pdf",
                               key=f"dl_{pdf}", use_container_width=True)


def _contact():
    st.markdown(
        f'<div class="ec-contact">For further questions or concerns regarding this research, '
        f'please contact the researcher, the research supervisor {SUPERVISOR}, or the '
        f'university, using the contact details provided in the Participant Information '
        f'Sheet.</div>', unsafe_allow_html=True)


def consent_screen():
    """The single-page welcome, disclaimer and consent screen.
    Returns "consent" or "decline" when a button is pressed, otherwise None."""
    _header()
    st.markdown(
        '<div class="ec-h1">Welcome to the Research Prototype</div>'
        f'<p class="ec-p">This interactive prototype has been developed as part of an {PROGRAMME} '
        f'dissertation research project under the supervision of {SUPERVISOR}.</p>'
        '<p class="ec-p">The purpose of this research is to evaluate the prototype\'s '
        'functionality, usability and effectiveness through participant testing and feedback.</p>'
        '<p class="ec-p">Participation is entirely voluntary. This prototype is intended solely '
        'for academic research and evaluation purposes and is not a publicly hosted commercial '
        'service.</p>', unsafe_allow_html=True)

    # Kept accurate to what the app really does: nothing is saved until the
    # participant presses Submit, and then only the items listed here
    # (see submit_button in app.py and decision_log.py).
    st.markdown(
        '<div class="ec-box" role="note"><h4>⚠️ Privacy and professional disclaimer</h4><ul>'
        '<li>This prototype is experimental. It does not keep what you enter while you use it. '
        'Only when you press <b>Submit</b> does it record your participant code, alert threshold '
        'settings, flagged contracts and the reasons you give, as described in the Participant '
        'Information Sheet. If you leave without submitting, nothing is recorded.</li>'
        '<li>Please do not enter sensitive personal or financial information, or confidential '
        'employer, client or contract details.</li>'
        '<li>The prototype does not provide professional financial, accounting or investment '
        'advice. Please consult a qualified professional where appropriate.</li>'
        '<li>You may stop taking part at any time, and withdraw your data as set out in the '
        'research documents.</li></ul></div>', unsafe_allow_html=True)

    _documents()

    st.markdown('<div class="ec-label">Your consent</div>', unsafe_allow_html=True)
    c1 = st.checkbox(CONSENT_1, key="consent_1", value=False)
    c2 = st.checkbox(CONSENT_2, key="consent_2", value=False)
    choice = None
    if st.button("I Consent — Launch Prototype", type="primary", use_container_width=True,
                 key="consent_go", disabled=not (c1 and c2)):
        choice = "consent"
    if not (c1 and c2):
        st.caption("Tick both boxes to launch the prototype.")
    if st.button("Decline and Exit", use_container_width=True, key="consent_decline"):
        choice = "decline"
    _contact()
    return choice


def declined_screen():
    """Shown after "Decline and Exit". Returns True to go back to the consent screen."""
    _header()
    st.markdown(
        '<div class="ec-h1">Thank you</div>'
        '<p class="ec-p">You have chosen not to take part. Nothing has been recorded. '
        'You can now close this page.</p>', unsafe_allow_html=True)
    back = st.button("Return to the welcome screen", use_container_width=True, key="declined_back")
    _contact()
    return back


def debrief(submitted=True):
    """Post-participation thank-you and debrief (shown after Submit)."""
    _header()
    saved = ("" if submitted else '<p class="ec-p">Your session has ended. Nothing from this '
             'session was submitted or recorded.</p>')
    st.markdown(
        f'<div class="ec-h1">Thank you for taking part</div>{saved}'
        '<p class="ec-p">This prototype was used for academic research only, to compare a random '
        'forest with a historical benchmark for spotting cost overrun risk on road contracts, '
        'and to evaluate how useful the prototype is. It is not a tool for live contract '
        'decisions.</p>'
        '<p class="ec-p"><b>Next step:</b> please return to the researcher for the short '
        'follow-up interview, which is how feedback is collected for this study, as described '
        'in the Participant Information Sheet. You can still ask questions or request '
        'withdrawal of your data as set out there.</p>', unsafe_allow_html=True)
    _documents()
    _contact()
