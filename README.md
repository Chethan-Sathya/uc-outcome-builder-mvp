# UC Outcome Builder — MVP v0.2
Independent Product Management research prototype. Bengaluru public service catalogue snapshot; advisory only, not affiliated with Urban Company.

## What changed
- The main page now supports 40 source-linked service and category entries across nine families: cleaning, pest control, AC/appliances, electrical, plumbing, carpentry, beauty/wellness, painting/wall décor and other (InstaHelp).
- A multi-need description is transformed into an editable checklist. AI selects a route and extracts known requirements; the deterministic validator retrieves only the confirmed listings. The Service Fit Report identifies candidate options and questions to clarify. **Listing-level information is not package coverage.**
- The detailed bathroom package comparison from v0.1 remains on a separate Streamlit page. Its original 25-record snapshot is retained. Other categories do not yet have verified package-level inclusions, quantities, exclusions or pricing. A genuinely unclear need is not a recommendation.
- InstaHelp is listed separately: it is excluded from the assignment's anchor cohort; no recurring plan, membership or offer is suggested. Product purchases are outside the service MVP.

## Run and deploy
Use Python 3.11 or 3.12. `pip install -r requirements.txt`; `streamlit run app.py`.
Use the existing GitHub repository and Streamlit app. Upload the contents of the ZIP to the repository root, replacing changed files. Keep directories `data/`, `pages/`, `tests/` and `.streamlit/`. Set Streamlit Secrets (not a committed file): `GROQ_API_KEY` and optional `GROQ_MODEL` (default `openai/gpt-oss-20b`). Use rules-only for a key-free baseline. AI requests require explicit consent. Never upload credentials.

## Constraints and evaluation
No bookings, messages, account actions, scraping, pricing changes, professional management, memberships, or discounts. Do not enter participant personal information. Safety concerns stop routing; this is not medical, electrical, pest-treatment or appliance diagnostic advice. The catalogue is a dated public snapshot, not a live inventory. Confirm current terms independently. Human package-level review, live Groq inference, actual 50-case evaluation and real-user testing are pending. The local test suite uses mocked AI and deterministic logic: `python -m unittest discover -s tests -v`. The earlier v0.1 tests are retained. No new AI accuracy, user satisfaction or retention uplift is claimed. Compare AI to the rules-only baseline on the same inputs and independently confirmed expected outcomes.

## Files
- `app.py`, `multi_engine.py`, `data/catalogue.json`: all-category advisory experience.
- `data/catalogue.csv`: readable review copy of the 40 listing records.
- `pages/2_Bathroom_package_comparison.py`, `engine.py`, `data/knowledge.json`: detailed bathroom workflow retained from v0.1.
- `tests/`: original plus expanded software tests; `test_results.txt`: local run.
