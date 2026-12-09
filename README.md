# UC Outcome Builder — MVP v0.1
Independent product management research prototype. Bengaluru bathroom cleaning only. Not affiliated with Urban Company.

## Run locally
1. Use Python 3.11 or 3.12. Install `pip install -r requirements.txt`.
2. Optional: set `GROQ_API_KEY` in environment or create `.streamlit/secrets.toml` (never commit it). `GROQ_MODEL` defaults to `openai/gpt-oss-20b`; check actual model availability and JSON support during deployment.
3. `streamlit run app.py`. For a local baseline choose Rules-only; live AI requires a valid key and explicit consent. No live API call was made during packaging.

## Deploy
Create a separate GitHub repository (e.g. `uc-outcome-builder-mvp`), upload contents of this folder including `data/knowledge.json`, `requirements.txt`, `.streamlit/config.toml`, and `app.py`. Do not upload credentials or private survey files. At https://share.streamlit.io/ select the repository and `app.py`, configure secrets in Advanced settings:
```toml
GROQ_API_KEY = "YOUR_KEY"
GROQ_MODEL = "openai/gpt-oss-20b"
```
Deploy, open public URL in incognito, then test AI and rules-only separately. The model ID is a configurable starting choice, not confirmed to be available here. Do not paste keys into the chat or commit them.

## Test journey
1. Select Bengaluru; genuine need Yes; describe: `Clean one bathroom, floor tiles and two mirrors. Also address hard-water stains.`
2. Consent if AI-assisted. Extract needs; correct checklist and enter missing quantities (0 means unknown).
3. Confirm checklist and generate report. Compare package rows and inspect evidence IDs. Extra mirror is potential add-on only; stain removal unknown. No automatic service booking.
4. Try no need, another city, unsafe description, missing quantity, and AI-unavailable fallback. No actual paid booking, message, account action or scraping.

## Architecture
Deterministic safety/scope/privacy gates → model route & requirement extraction (or rules baseline) → editable confirmation → local knowledge retrieval → deterministic package/coverage validator → report and trace. AI selects initial route; later tools are orchestrated deterministically. The AI cannot output coverage or execute external actions. A failed AI call is explicitly recorded as fallback, never counted as live inference success. Raw input is used in session memory and sent only on consent in AI mode; no persistent user task storage in app code. Provider retention policies are separate; never enter personal data. Simple keyword safety/privacy checks are not exhaustive.

## Verification status
`python -m unittest discover -s tests -v` checks 23 local engine behaviours, including mocked model route, not live model quality. `python -m py_compile app.py engine.py` verifies syntax. Streamlit and Groq runtime integration, public deployment, manual catalogue verification and independent 50-case AI evaluation are pending. KB v0.1 is a draft cached public snapshot, not verified live availability. No claims of actual retention uplift. The test report is development evidence, not final validation. The target-segment interviews and real-task tests are mandatory and pending.
