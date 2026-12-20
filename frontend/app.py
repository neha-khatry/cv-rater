import json
import os
import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="CV Rater", page_icon="📄")
st.title("CV Rater")
st.caption("Upload a PDF CV for section scores, fixes, and an optional job-description match.")

file = st.file_uploader("CV (PDF)", type="pdf")
jd = st.text_area("Job description (optional)", height=160)

NEXT = {
    "parse": "Scoring each section...",
    "score": "Fact-checking the feedback...",
    "critic": "Matching the job description..." if jd.strip() else "Finishing up...",
    "match": "Finishing up...",
}
LABELS = {
    "parse": "Read your CV",
    "score": "Scored the sections",
    "critic": "Fact-checked the feedback",
    "match": "Matched the job description",
}

if st.button("Rate my CV", type="primary", disabled=file is None):
    st.session_state.pop("result", None)
    error = None

    with st.status("Reading your CV...", expanded=True) as status:
        st.caption("Free models can take a minute. Re-uploading the same CV later is instant, since results are cached.")
        try:
            with httpx.stream(
                "POST",
                f"{API_URL}/rate/stream",
                files={"file": (file.name, file.getvalue(), "application/pdf")},
                data={"job_description": jd},
                timeout=httpx.Timeout(300, connect=10),
            ) as resp:
                if resp.status_code != 200:
                    resp.read()
                    try:
                        error = resp.json().get("detail", resp.text)
                    except ValueError:
                        error = resp.text
                else:
                    for line in resp.iter_lines():
                        if not line:
                            continue
                        ev = json.loads(line)
                        if ev["event"] == "step":
                            st.write(f"✅ {LABELS[ev['node']]}: {ev['detail']}")
                            status.update(label=NEXT[ev["node"]])
                        elif ev["event"] == "result":
                            st.session_state["result"] = ev["data"]
                        elif ev["event"] == "error":
                            error = ev["detail"]
        except httpx.ConnectError:
            error = "Can't reach the API. Is the FastAPI server running?"
        except httpx.TimeoutException:
            error = "The API stopped responding. Check the server terminal for model errors."
        except httpx.RequestError as e:
            error = f"Request failed: {e!r}"

        if error:
            status.update(label="Something went wrong", state="error")
        else:
            status.update(label="Done", state="complete", expanded=False)

    if error:
        st.error(error)

result = st.session_state.get("result")
if result:
    st.divider()
    st.metric("Overall score", f"{result['overall_score']}/100")
    st.progress(result["overall_score"] / 100)

    for note in result.get("notes", []):
        st.info(note)

    if result["top_fixes"]:
        st.subheader("Top fixes")
        for top_fix in result["top_fixes"]:
            st.markdown(f"- {top_fix}")

    st.subheader("Sections")
    for s in result["sections"]:
        with st.expander(f"{s['section'].title()} · {s['score']}/10"):
            if s["strengths"]:
                st.markdown("**Strengths**")
                for x in s["strengths"]:
                    st.markdown(f"- {x}")
            if s["issues"]:
                st.markdown("**Issues**")
                for x in s["issues"]:
                    st.markdown(f"- {x}")
            if s["fix"]:
                st.markdown(f"**Fix:** {s['fix']}")

    match = result.get("jd_match")
    if match:
        st.divider()
        st.subheader(f"Job match: {match['job_title']}")
        st.metric("Match score", f"{match['match_score']}%")
        icons = {"evidenced": "✅", "listed_only": "🟡", "missing": "❌"}
        for label, key in (("Required", "required"), ("Preferred", "preferred")):
            if match[key]:
                st.markdown(f"**{label}**")
                for m in match[key]:
                    st.markdown(f"{icons[m['status']]} {m['skill']}: {m['status'].replace('_', ' ')}")
