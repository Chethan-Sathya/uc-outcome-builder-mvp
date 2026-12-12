import csv
import io
import json
import os
import streamlit as st
from benchmark_runner import read_cases, evaluate_case, summarize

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
    if st.button("Run benchmark", disabled=not ready, type="primary"):
        rows = []
        progress = st.progress(0)
        for i, case in enumerate(cases):
            rows.append(evaluate_case(case, key, model, live=live))
            progress.progress((i+1)/len(cases), text=f"Completed {i+1}/{len(cases)}")
        st.session_state["benchmark_output"] = (digest, mode, model, approved, rows)
    output = st.session_state.get("benchmark_output")
    if output and output[0] == digest:
        _, run_mode, run_model, run_approved, rows = output
        summary = summarize(rows)
        st.subheader("Results — " + run_mode)
        st.caption("Model: "+run_model+" | Reference approvals: "+str(run_approved)+"/50")
        a,b,c = st.columns(3)
        a.metric("Rules exact agreement", f"{summary['rules_pass']}/50")
        b.metric("AI-mode end-to-end (incl. simulated)", f"{summary['end_to_end_pass']}/{summary['end_to_end_n']}" if summary["end_to_end_n"] else "Not run")
        c.metric("Live model agreement (failures counted)", f"{summary['live_pass']}/{summary['live_eligible']}" if summary["live_eligible"] else "Not run")
        st.json(summary)
        st.caption("Successful live responses, deterministic gates, simulated and real fallbacks are counted separately. Exact route + unordered checklist agreement is not factual grounding or user satisfaction. The 48 natural cases exclude two deliberately simulated failures.")
        st.dataframe(rows, use_container_width=True)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        st.download_button("Download case results CSV", buf.getvalue(), "uc_benchmark_results.csv", "text/csv")
        st.download_button("Download summary JSON", json.dumps({"dataset_sha256":digest,"model":run_model,"run_mode":run_mode,"approved_references":run_approved,**summary},indent=2), "uc_benchmark_summary.json","application/json")
