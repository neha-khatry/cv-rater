
import html
import json
import os

import httpx
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="CV Rater",
    page_icon="📄",
    layout="centered",
)


# --------------------------------------------------
# COLOR SYSTEM
# --------------------------------------------------

COLORS = {
    "background": "#F8F1EA",
    "surface": "#FFFDF9",
    "surface_alt": "#EFE2D6",
    "accent": "#A9664D",
    "accent_light": "#C98F70",
    "text": "#40251F",
    "muted": "#8B8179",
    "border": "#E3C7B5",
    "success": "#718A70",
    "warning": "#B78A50",
    "danger": "#B66D63",
}


def get_score_color(score):
    score = max(0, min(100, float(score)))

    if score >= 80:
        return COLORS["success"]
    elif score >= 60:
        return COLORS["accent"]
    elif score >= 40:
        return COLORS["warning"]

    return COLORS["danger"]


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown(
    """
<style>

:root {
    --bg: #F8F1EA;
    --surface: #FFFDF9;
    --surface-alt: #EFE2D6;
    --accent: #A9664D;
    --accent-light: #C98F70;
    --text: #40251F;
    --muted: #8B8179;
    --border: #E3C7B5;

    --success: #718A70;
    --warning: #B78A50;
    --danger: #B66D63;
}

/* -----------------------------------------
   APPLICATION
----------------------------------------- */

.stApp {
    background: var(--bg);
    color: var(--text);
}

[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 760px;
    padding-top: 3.5rem;
    padding-bottom: 4rem;
}

/* Remove Streamlit chrome */

[data-testid="stToolbar"],
[data-testid="stDecoration"],
footer,
#MainMenu {
    display: none !important;
}

[data-testid="stHeaderActionElements"] {
    display: none;
}

/* -----------------------------------------
   TYPOGRAPHY
----------------------------------------- */

html, body, [class*="css"] {
    font-family: -apple-system, BlinkMacSystemFont,
                 "Segoe UI", sans-serif;
}

h1 {
    color: var(--text) !important;
    font-size: 2.1rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.045em !important;
    margin-bottom: 0.25rem !important;
}

h2, h3 {
    color: var(--text) !important;
    font-weight: 650 !important;
    letter-spacing: -0.025em !important;
}

p, label {
    color: var(--text);
}

[data-testid="stCaptionContainer"] {
    color: var(--muted);
    font-size: 0.82rem;
    line-height: 1.6;
}

/* -----------------------------------------
   INPUTS
----------------------------------------- */

[data-testid="stFileUploader"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 0.45rem;
}

[data-testid="stFileUploader"] section {
    background: transparent;
    border: none;
}

[data-testid="stFileUploaderDropzone"] {
    background: var(--surface);
}

[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] small {
    color: var(--muted) !important;
}

[data-testid="stTextArea"] textarea {
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 0.9rem;
    line-height: 1.6;
}

[data-testid="stTextArea"] textarea:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 1px var(--accent);
}

[data-testid="stTextArea"] textarea::placeholder {
    color: #A99B90;
}

/* -----------------------------------------
   BUTTONS
----------------------------------------- */

.stButton > button {
    background: var(--accent);
    color: #FFFDF9;
    border: 1px solid var(--accent);
    border-radius: 5px;
    padding: 0.55rem 1.25rem;
    font-size: 0.88rem;
    font-weight: 650;
    transition: background 0.2s ease;
}

.stButton > button:hover {
    background: #8E533F;
    border-color: #8E533F;
    color: #FFFDF9;
}

.stButton > button:focus {
    box-shadow: 0 0 0 2px var(--bg),
                0 0 0 4px var(--accent);
}

.stButton > button:disabled {
    background: #D8C5B7;
    border-color: #D8C5B7;
    color: #FFFDF9;
}

/* -----------------------------------------
   SCORE CARD
----------------------------------------- */

.score-card {
    border: 1px solid var(--border);
    border-radius: 7px;
    background: var(--surface);
    padding: 1.25rem 1.4rem;
    margin: 1.5rem 0 0.7rem;
}

.score-label {
    font-size: 0.76rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    font-weight: 700;
    color: var(--muted);
}

.score-value {
    font-size: 2.8rem;
    font-weight: 750;
    letter-spacing: -0.055em;
    line-height: 1.25;
    color: var(--text);
}

.score-value span {
    font-size: 1rem;
    font-weight: 450;
    color: var(--muted);
    margin-left: 0.25rem;
    letter-spacing: 0;
}

.score-track {
    height: 5px;
    background: var(--surface-alt);
    border-radius: 3px;
    margin-top: 0.7rem;
    overflow: hidden;
}

.score-fill {
    height: 5px;
    border-radius: 3px;
}

/* -----------------------------------------
   NOTES
----------------------------------------- */

.note {
    font-size: 0.86rem;
    color: var(--muted);
    border-left: 2px solid var(--accent-light);
    padding: 0.2rem 0 0.2rem 0.8rem;
    margin: 0.65rem 0;
    line-height: 1.65;
}

/* -----------------------------------------
   TOP FIXES
----------------------------------------- */

.fix-item {
    display: flex;
    gap: 0.8rem;
    align-items: flex-start;
    padding: 0.8rem 0;
    border-bottom: 1px solid var(--border);
    color: var(--text);
    font-size: 0.91rem;
    line-height: 1.65;
}

.fix-number {
    color: var(--accent);
    font-size: 0.8rem;
    font-weight: 750;
    min-width: 23px;
}

/* -----------------------------------------
   SKILL MATCH
----------------------------------------- */

.skill-list {
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--surface);
    overflow: hidden;
}

.skill-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    padding: 0.65rem 0.9rem;
    border-bottom: 1px solid #F0E7DF;
    font-size: 0.9rem;
}

.skill-row:last-child {
    border-bottom: none;
}

.skill-name {
    color: var(--text);
}

.badge {
    font-size: 0.71rem;
    font-weight: 650;
    padding: 0.2rem 0.55rem;
    border-radius: 4px;
    border: 1px solid transparent;
    white-space: nowrap;
}

.b-ok {
    background: #E6EDE3;
    color: #526D51;
}

.b-mid {
    background: #F3E9D5;
    color: #8C6937;
    border-color: #E9DCC2;
}

.b-no {
    background: #F3E3DF;
    color: #995A53;
}

.group-label {
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    font-weight: 700;
    color: var(--muted);
    margin: 1.3rem 0 0.55rem;
}

/* -----------------------------------------
   EXPANDERS
----------------------------------------- */

[data-testid="stExpander"] {
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--surface);
    margin-bottom: 0.55rem;
}

[data-testid="stExpander"] summary {
    color: var(--text);
    font-weight: 550;
}

[data-testid="stExpander"] summary:hover {
    color: var(--accent);
}

[data-testid="stExpander"] details {
    border: none;
}

/* -----------------------------------------
   CONTAINERS
----------------------------------------- */

[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface);
    border-color: var(--border);
    border-radius: 6px;
}

/* -----------------------------------------
   STATUS
----------------------------------------- */

[data-testid="stStatusWidget"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
}

[data-testid="stAlert"] {
    border-radius: 6px;
}

/* -----------------------------------------
   DIVIDERS
----------------------------------------- */

hr {
    border-color: var(--border);
}

/* -----------------------------------------
   FOOTER
----------------------------------------- */

.footer {
    color: var(--muted);
    font-size: 0.7rem;
    letter-spacing: 0.1em;
    text-align: center;
    padding-top: 1rem;
}

/* -----------------------------------------
   RESPONSIVE
----------------------------------------- */

@media (max-width: 600px) {
    .block-container {
        padding: 2rem 1rem 3rem;
    }

    h1 {
        font-size: 1.8rem !important;
    }

    .score-value {
        font-size: 2.4rem;
    }

    .skill-row {
        gap: 0.5rem;
    }
}

</style>
""",
    unsafe_allow_html=True,
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def score_card(label: str, value: int, suffix: str, pct: int) -> str:
    pct = max(0, min(100, int(pct)))
    color = get_score_color(pct)

    return (
        f'<div class="score-card">'
        f'<div class="score-label">{html.escape(str(label))}</div>'
        f'<div class="score-value" style="color:{color}">'
        f'{html.escape(str(value))}'
        f'<span>{html.escape(suffix)}</span>'
        f'</div>'
        f'<div class="score-track">'
        f'<div class="score-fill" style="width:{pct}%; background:{color}"></div>'
        f'</div>'
        f'</div>'
    )


BADGES = {
    "evidenced": ("Evidenced", "b-ok"),
    "listed_only": ("Listed only", "b-mid"),
    "missing": ("Missing", "b-no"),
}


def render_skill(skill):
    name = html.escape(str(skill.get("skill", "Unknown skill")))
    status = skill.get("status", "missing")

    label, css_class = BADGES.get(
        status,
        ("Unknown", "b-mid"),
    )

    return (
        f'<div class="skill-row">'
        f'<span class="skill-name">{name}</span>'
        f'<span class="badge {css_class}">{label}</span>'
        f'</div>'
    )


def render_top_fixes(fixes):
    for i, fix in enumerate(fixes, 1):
        if isinstance(fix, dict):
            fix = (
                fix.get("fix")
                or fix.get("description")
                or str(fix)
            )

        st.markdown(
            f"""
            <div class="fix-item">
                <span class="fix-number">{i:02d}</span>
                <span>{html.escape(str(fix))}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    """
    <div style="
        color: #A9664D;
        font-size: 0.7rem;
        font-weight: 750;
        letter-spacing: 0.15em;
        margin-bottom: 0.8rem;
    ">
        CAREER DOCUMENT REVIEW
    </div>
    """,
    unsafe_allow_html=True,
)

st.title("CV Rater")

st.caption(
    "Upload a PDF CV for section scores, practical improvements, "
    "and an optional job-description match."
)

st.markdown(
    '<hr style="margin: 1.6rem 0; border-color: #E3C7B5;">',
    unsafe_allow_html=True,
)


# --------------------------------------------------
# INPUT
# --------------------------------------------------

file = st.file_uploader(
    "CV (PDF)",
    type="pdf",
)

jd = st.text_area(
    "Job description (optional)",
    height=140,
    placeholder=(
        "Paste the job description here to evaluate "
        "how well your CV matches the role..."
    ),
)

st.caption(
    "Your CV is processed by a third-party language model provider. "
    "Avoid uploading anything you would not share."
)


# --------------------------------------------------
# PROGRESS MESSAGES
# --------------------------------------------------

NEXT = {
    "parse": "Scoring each section...",
    "score": "Fact-checking the feedback...",
    "critic": (
        "Matching the job description..."
        if jd.strip()
        else "Finishing up..."
    ),
    "match": "Finishing up...",
}

LABELS = {
    "parse": "Read your CV",
    "score": "Scored the sections",
    "critic": "Fact-checked the feedback",
    "match": "Matched the job description",
}


# --------------------------------------------------
# STREAMING EVALUATION
# --------------------------------------------------

if st.button(
    "Rate my CV  →",
    type="primary",
    disabled=file is None,
):

    st.session_state.pop("result", None)
    error = None

    with st.status(
        "Reading your CV...",
        expanded=True,
    ) as status:

        st.caption(
            "Free models can take a minute. Re-uploading the same CV "
            "later is instant, since results are cached."
        )

        try:
            with httpx.stream(
                "POST",
                f"{API_URL}/rate/stream",
                files={
                    "file": (
                        file.name,
                        file.getvalue(),
                        "application/pdf",
                    )
                },
                data={
                    "job_description": jd,
                },
                timeout=httpx.Timeout(
                    300,
                    connect=10,
                ),
            ) as resp:

                if resp.status_code != 200:
                    resp.read()

                    try:
                        error = resp.json().get(
                            "detail",
                            resp.text,
                        )
                    except ValueError:
                        error = resp.text

                else:
                    for line in resp.iter_lines():

                        if not line:
                            continue

                        ev = json.loads(line)

                        if ev["event"] == "step":
                            st.write(
                                f"✓ {LABELS[ev['node']]}: "
                                f"{ev['detail']}"
                            )

                            status.update(
                                label=NEXT[ev["node"]]
                            )

                        elif ev["event"] == "result":
                            st.session_state["result"] = ev["data"]
                            st.session_state["result_file"] = file.file_id

                        elif ev["event"] == "error":
                            error = ev["detail"]

        except httpx.ConnectError:
            error = (
                "Can't reach the API. "
                "Is the FastAPI server running?"
            )

        except httpx.TimeoutException:
            error = (
                "The API stopped responding. "
                "Check the server terminal for model errors."
            )

        except httpx.RequestError as e:
            error = f"Request failed: {e!r}"

        if error:
            status.update(
                label="Something went wrong",
                state="error",
            )
        else:
            status.update(
                label="Done",
                state="complete",
                expanded=False,
            )

    if error:
        st.error(error)


# --------------------------------------------------
# RESULTS
# --------------------------------------------------

result = st.session_state.get("result")

if result:

    st.markdown(
        '<hr style="margin: 2rem 0; border-color: #E3C7B5;">',
        unsafe_allow_html=True,
    )

    # ----------------------------------------------
    # OVERALL SCORE
    # ----------------------------------------------

    st.markdown(
        '<div class="group-label">YOUR RESULTS</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        score_card(
            "Overall score",
            result["overall_score"],
            "/100",
            result["overall_score"],
        ),
        unsafe_allow_html=True,
    )

    # ----------------------------------------------
    # EVALUATION NOTES
    # ----------------------------------------------

    for note in result.get("notes", []):

        st.markdown(
            f'<div class="note">{html.escape(str(note))}</div>',
            unsafe_allow_html=True,
        )

    # ----------------------------------------------
    # TOP FIXES
    # ----------------------------------------------

    if result["top_fixes"]:

        st.subheader("Top fixes")

        with st.container(border=True):
            render_top_fixes(result["top_fixes"])

    # ----------------------------------------------
    # SECTION SCORES
    # ----------------------------------------------

    st.subheader("Sections")

    for s in result["sections"]:

        with st.expander(
            f"{s['section'].title()} · {s['score']}/10"
        ):

            if s["strengths"]:
                st.markdown("**Strengths**")

                for x in s["strengths"]:
                    st.markdown(f"- {x}")

            if s["issues"]:
                st.markdown("**Issues**")

                for x in s["issues"]:
                    st.markdown(f"- {x}")

            if s["fix"]:
                st.markdown("**Suggested improvement**")
                st.write(s["fix"])

    # ----------------------------------------------
    # JOB DESCRIPTION MATCH
    # ----------------------------------------------

    match = result.get("jd_match")

    if match:

        st.subheader(
            f"Job match: {match['job_title']}"
        )

        st.markdown(
            score_card(
                "Match score",
                match["match_score"],
                "%",
                match["match_score"],
            ),
            unsafe_allow_html=True,
        )

        for label, key in (
            ("Required", "required"),
            ("Preferred", "preferred"),
        ):

            if match[key]:

                st.markdown(
                    f'<div class="group-label">{label}</div>',
                    unsafe_allow_html=True,
                )

                rows = "".join(
                    render_skill(m)
                    for m in match[key]
                )

                st.markdown(
                    f'<div class="skill-list">{rows}</div>',
                    unsafe_allow_html=True,
                )

        st.caption(
            "Evidenced: used in a project or experience entry. "
            "Listed only: in your skills list but not backed by a project. "
            "Missing: not found in the CV."
        )

if file and result and st.session_state.get("result_file") == file.file_id:

    # start a new chat when a different file is uploaded
    if st.session_state.get("chat_file") != file.file_id:
        st.session_state["chat_file"] = file.file_id
        st.session_state["chat"] = []

    st.subheader("Ask about your CV")

    for turn in st.session_state["chat"]:
        with st.chat_message(turn["role"]):
            st.markdown(turn["text"])

    question = st.chat_input("e.g. Why did my projects score this?", max_chars=500)

    if question:
        with st.chat_message("user"):
            st.markdown(question)

        history = "\n".join(
            f"{t['role']}: {t['text']}" for t in st.session_state["chat"][-6:]
        )[-4000:]

        try:
            with st.spinner("Thinking..."):
                resp = httpx.post(
                    f"{API_URL}/ask",
                    files={"file": (file.name, file.getvalue(), "application/pdf")},
                    data={
                        "question": question,
                        "rating": json.dumps(result)[:8000],
                        "history": history,
                    },
                    timeout=httpx.Timeout(300, connect=10),
                )
            resp.raise_for_status()
            answer = resp.json()["answer"]
        except httpx.HTTPError as e:
            st.error(f"Couldn't get an answer: {e}")
        else:
            with st.chat_message("assistant"):
                st.markdown(answer)
            st.session_state["chat"] += [
                {"role": "user", "text": question},
                {"role": "assistant", "text": answer},
            ]

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown(
    """
    <br>
    <hr>
    <div class="footer">
        CV RATER · CAREER DOCUMENT REVIEW
    </div>
    """,
    unsafe_allow_html=True,
)
