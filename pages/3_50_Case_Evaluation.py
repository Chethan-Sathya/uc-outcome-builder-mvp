import csv
import io
import json
import os
import time
import streamlit as st
from benchmark_runner import read_cases, summarize, PacedExtractor, run_batch

st.set_page_config(page_title="50-case evaluation", layout="wide")
st.title("50-case paired benchmark")
st.caption("Original v0.2 route/key contract, current rules and catalogue. Not a v0.3 detail extraction or customer-outcome evaluation.")
st.warning("Use only synthetic, non-personal test cases. Draft references are not independent ground truth.")
uploaded = st.file_uploader("Upload original or post-fix 50-case CSV", type=["csv"])
mode = st.radio("Run type", ["Rules-only", "Live AI + Rules-only"])
consent = st.checkbox("I confirm these are synthetic/non-personal cases and authorize sending eligible descriptions to Groq.")
try:
    key = st.secrets.get("GROQ_API_KEY", "")
    model = st.secrets.get("GROQ_MODEL", "openai/gpt-oss-20b")
except Exception:
    key, model = "", "openai/gpt-oss-20b"
key = key or os.getenv("GROQ_API_KEY", "")
model = os.getenv("GROQ_MODEL", model)
st.caption("Configured model: " + model)
if uploaded:
    try:
        cases, digest = read_cases(uploaded.getvalue())
    except (ValueError, UnicodeError) as exc:
        st.error(str(exc))
        st.stop()
    approved = sum(r["reference_approval"].strip().lower() == "approved" for r in cases)
    st.write({"cases": len(cases), "approved_references": approved, "dataset_sha256": digest})
    draft = st.checkbox("Allow exploratory evaluation against draft references")
    live = mode.startswith("Live")
    ready = (approved == len(cases) or draft) and (not live or bool(key and consent))
    if live and not key:
        st.warning("Configure GROQ_API_KEY in Streamlit Secrets; never paste it into the CSV.")
    interval = st.number_input("Minimum seconds between live requests", 0, 60, 10, disabled=not live)
    retries = st.number_input("Maximum HTTP 429 retries per case", 0, 2, 1, disabled=not live)
    batch = st.number_input("Cases per batch", 1, 50, 5)
    signature = (digest, mode, model, approved, "paced-v1")
    state = st.session_state.get("paced_benchmark")
    if state is None or state["signature"] != signature:
        state = {"signature": signature, "rows": [], "next_at": 0}
        st.session_state["paced_benchmark"] = state
    rows = state["rows"]
    remaining = max(0, state["next_at"] - time.monotonic())
    st.write(f"Completed {len(rows)}/{len(cases)}")
    if remaining > 0 and live:
        st.warning(f"Provider cooldown / pacing: {remaining:.0f} seconds remaining when this page rendered. Refresh cooldown before continuing.")
        st.button("Refresh cooldown")
    if st.button("Run next batch" if rows else "Run benchmark", disabled=not ready or len(rows)==len(cases) or (live and remaining>0), type="primary"):
        pacer = PacedExtractor(interval=interval, retries=retries, next_at=state["next_at"])
        progress = st.progress(len(rows)/len(cases))
        def checkpoint(result):
            state["next_at"] = pacer.next_at
            progress.progress(len(rows)/len(cases), text=f"Completed {len(rows)}/{len(cases)}")
        paused = run_batch(cases, rows, key, model, live, pacer, limit=batch, on_result=checkpoint)
        state["next_at"] = pacer.next_at
        if paused:
            st.warning("HTTP 429 retries exhausted or provider cooldown too long. This case is recorded as fallback. Remaining cases are paused; resume after cooldown.")
        else:
            st.success(f"Batch completed: {len(rows)}/{len(cases)}.")
    if st.button("Clear current run", disabled=not rows):
        state["rows"].clear()
        st.rerun()
    st.caption("Progress is retained within this browser session only. Download partial results before closing or rebooting. Do not start a new run to bypass provider cooldown.")
    if rows:
        run_mode, run_model, run_approved = mode, model, approved
        summary = summarize(rows)
        st.subheader(("Results" if len(rows)==50 else "Partial results") + " — " + run_mode)
        st.caption("Model: "+run_model+" | Reference approvals: "+str(run_approved)+"/50")
        a,b,c = st.columns(3)
        a.metric("Rules exact agreement", f"{summary['rules_pass']}/{len(rows)}")
        b.metric("AI-mode end-to-end (incl. simulated)", f"{summary['end_to_end_pass']}/{summary['end_to_end_n']}" if summary["end_to_end_n"] else "Not run")
        c.metric("Live model agreement (failures counted)", f"{summary['live_pass']}/{summary['live_eligible']}" if summary["live_eligible"] else "Not run")
        summary.update(assigned_cases=50, completed_cases=len(rows), provider_attempts=sum(r["provider_attempts"] for r in rows), http_429_events=sum(r["http_429_events"] for r in rows))
        st.json(summary)
        st.caption("Successful live responses, deterministic gates, simulated and real fallbacks are counted separately. Exact route + unordered checklist agreement is not factual grounding or user satisfaction. The 48 natural cases exclude two deliberately simulated failures.")
        st.dataframe(rows, use_container_width=True)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        st.download_button("Download case results CSV", buf.getvalue(), "uc_benchmark_results.csv", "text/csv")
        st.download_button("Download summary JSON", json.dumps({"dataset_sha256":digest,"model":run_model,"run_mode":run_mode,"approved_references":run_approved,**summary},indent=2), "uc_benchmark_summary.json","application/json")
