"""Paired v0.2 benchmark: draft references, no automatic bookings, no live calls in tests."""
import csv
import hashlib
import io
import time
import math
from email.utils import parsedate_to_datetime
from collections import Counter
import multi_engine as engine

REQUIRED = {"case_id", "stratum", "customer_input", "city", "genuine_need",
            "expected_route", "expected_keys", "simulate_ai_failure", "reference_approval"}
ROUTES = {"confirm", "no_need", "advisory_only", "location_unverified",
          "clarify", "safety_escalation", "privacy_block"}

def keyset(value):
    return set(x.strip() for x in value.split(";") if x.strip())

def read_cases(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not REQUIRED.issubset(reader.fieldnames or []):
        raise ValueError("Missing benchmark columns")
    rows = list(reader)
    if len(rows) != 50 or len({r["case_id"] for r in rows}) != 50:
        raise ValueError("Exactly 50 unique cases required")
    for r in rows:
        if any(r.get(k) is None for k in REQUIRED):
            raise ValueError("Incomplete row")
        if (r["expected_route"] not in ROUTES or
            not keyset(r["expected_keys"]).issubset(engine.KEYS) or
            r["genuine_need"] not in {"Yes", "No", "Unsure"} or
            r["simulate_ai_failure"] not in {"Yes", "No"} or
            len(r["customer_input"]) > 1500):
            raise ValueError("Invalid benchmark field: " + r["case_id"])
    return rows, hashlib.sha256(raw).hexdigest()

def matches(case, result):
    return (case["expected_route"] == result["route"] and
            keyset(case["expected_keys"]) == set(result["keys"]))

def evaluate_case(case, key="", model="openai/gpt-oss-20b", live=False, extractor=engine.live_extract):
    args = (case["customer_input"], case["city"], case["genuine_need"])
    rules = engine.start(*args, mode="rules")
    row = dict(case_id=case["case_id"], stratum=case["stratum"],
               expected_route=case["expected_route"], expected_keys=case["expected_keys"],
               reference_approval=case["reference_approval"],
               rules_actual_route=rules["route"], rules_actual_keys=";".join(sorted(rules["keys"])),
               rules_pass=matches(case, rules), ai_status="NOT_RUN",
               ai_actual_route="", ai_actual_keys="", ai_exact_pass=None,
               live_model_exact_pass=None, fallback_exact_pass=None, error_category="",
               raw_model_route="", raw_model_keys="", elapsed_ms=None)
    if not live:
        return row
    # Synthetic failure cases are executed separately, never sent to the provider.
    simulated = case["simulate_ai_failure"] == "Yes"
    captured = {}
    def capture(*args):
        if simulated:
            raise TimeoutError("Synthetic failure")
        route, keys = extractor(*args)
        captured.update(route=route, keys=keys)
        return route, keys
    t = time.monotonic()
    ai = engine.start(*args, mode="ai", key="simulation" if simulated else key,
                      model=model, extractor=capture)
    row["elapsed_ms"] = round((time.monotonic()-t)*1000)
    tools = {e["tool"]: e for e in ai["trace"]}
    passed = matches(case, ai)
    row.update(ai_actual_route=ai["route"], ai_actual_keys=";".join(sorted(ai["keys"])),
               ai_exact_pass=passed, raw_model_route=captured.get("route",""),
               raw_model_keys=";".join(sorted(captured.get("keys",[]))))
    if "fallback" in tools:
        row["ai_status"] = "SIMULATED_FALLBACK" if simulated else "API_OR_VALIDATION_FALLBACK"
        row["fallback_exact_pass"] = passed
        row["error_category"] = tools.get("ai_error_category", {}).get("status","")
    elif "ai_route_and_extract" in tools:
        row["ai_status"] = "LIVE_MODEL_RESPONSE"
        row["live_model_exact_pass"] = passed
    else:
        row["ai_status"] = "DETERMINISTIC_GATE"
    return row

def summarize(rows):
    counts = Counter(r["ai_status"] for r in rows)
    live = [r for r in rows if r["ai_status"] == "LIVE_MODEL_RESPONSE"]
    eligible = [r for r in rows if r["ai_status"] in {"LIVE_MODEL_RESPONSE","API_OR_VALIDATION_FALLBACK"}]
    natural = [r for r in rows if r["ai_status"] not in {"NOT_RUN","SIMULATED_FALLBACK"}]
    fallback = [r for r in rows if r["fallback_exact_pass"] is not None]
    return dict(total=len(rows), rules_pass=sum(r["rules_pass"] for r in rows),
                end_to_end_pass=sum(r["ai_exact_pass"] is True for r in rows),
                end_to_end_n=sum(r["ai_exact_pass"] is not None for r in rows),
                live_pass=sum(r["live_model_exact_pass"] is True for r in live),
                live_responses=len(live), live_eligible=len(eligible),
                natural_pass=sum(r["ai_exact_pass"] is True for r in natural),
                natural_n=len(natural),
                natural_rules_pass=sum(r["rules_pass"] for r in natural),
                fallback_pass=sum(r["fallback_exact_pass"] is True for r in fallback),
                fallback_n=len(fallback), status_counts=dict(counts))

# Benchmark-only throttling. Never change the interactive MVP's routing or model.
def retry_after_seconds(exc, wall_clock=time.time):
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None) or getattr(exc, "headers", None) or {}
    value = headers.get("retry-after") or headers.get("Retry-After")
    if value is None:
        return None
    try:
        seconds = float(value)
    except (ValueError, TypeError):
        try:
            seconds = parsedate_to_datetime(value).timestamp() - wall_clock()
        except (ValueError, TypeError, OverflowError, AttributeError):
            return None
    return max(0.0, seconds) if math.isfinite(seconds) else None

class PacedExtractor:
    def __init__(self, extractor=engine.live_extract, interval=10, retries=1,
                 max_wait=30, next_at=0, clock=time.monotonic, sleep=time.sleep):
        if not 0 <= interval <= 60 or not 0 <= retries <= 2 or not 0 <= max_wait <= 60:
            raise ValueError("Invalid pacing configuration")
        self.extractor, self.interval, self.retries = extractor, interval, retries
        self.max_wait, self.next_at, self.clock, self.sleep = max_wait, next_at, clock, sleep
        self.attempts = self.rate_limits = 0

    def __call__(self, *args):
        for attempt in range(self.retries + 1):
            delay = max(0, self.next_at - self.clock())
            if delay:
                self.sleep(delay)
            self.attempts += 1
            self.next_at = self.clock() + self.interval
            try:
                return self.extractor(*args)
            except Exception as exc:
                if getattr(exc, "status_code", getattr(exc, "code", None)) != 429:
                    raise
                self.rate_limits += 1
                hint = retry_after_seconds(exc)
                backoff = 15 * (2 ** attempt)
                delay = max(self.interval, backoff, hint or 0)
                self.next_at = max(self.next_at, self.clock() + delay)
                # Do not sleep through a long provider cooldown or issue another request.
                if attempt == self.retries or delay > self.max_wait:
                    if hint is None:
                        self.next_at = max(self.next_at, self.clock() + 60)
                    raise

def run_batch(cases, rows, key, model, live, pacer, limit=5, on_result=None):
    """Append finalized rows once; pause on exhausted 429; no calls for completed IDs."""
    if not 1 <= limit <= 50:
        raise ValueError("Invalid batch size")
    done = {r["case_id"] for r in rows}
    for case in [c for c in cases if c["case_id"] not in done][:limit]:
        a, b = pacer.attempts, pacer.rate_limits
        result = evaluate_case(case, key, model, live=live, extractor=pacer)
        result["provider_attempts"] = pacer.attempts - a
        result["http_429_events"] = pacer.rate_limits - b
        rows.append(result)
        if on_result:
            on_result(result)
        if result["error_category"] == "HTTP_429":
            return True
    return False
