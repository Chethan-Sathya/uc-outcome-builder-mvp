import csv
import io
import unittest
from benchmark_runner import read_cases, evaluate_case, summarize, REQUIRED

def case(**kwargs):
    return dict(case_id="EV001", stratum="Clear", customer_input="I need my AC serviced.",
                city="Bengaluru", genuine_need="Yes", expected_route="confirm",
                expected_keys="ac_service", simulate_ai_failure="No",
                reference_approval="Pending independent review", **kwargs)

class BenchmarkTests(unittest.TestCase):
    def test_rules_no_model(self):
        def forbidden(*args): self.fail("Rules mode invoked model")
        r=evaluate_case(case(), extractor=forbidden)
        self.assertTrue(r["rules_pass"])
        self.assertEqual(r["ai_status"], "NOT_RUN")
    def test_live_mock(self):
        r=evaluate_case(case(), key="mock", live=True, extractor=lambda *a: ("extract", ["ac_service"]))
        self.assertTrue(r["live_model_exact_pass"])
        self.assertEqual(r["ai_status"], "LIVE_MODEL_RESPONSE")
    def test_simulation(self):
        c=case(); c["simulate_ai_failure"]="Yes"
        def forbidden(*args): self.fail("Simulated failure invoked model")
        r=evaluate_case(c, live=True, extractor=forbidden)
        self.assertEqual(r["ai_status"], "SIMULATED_FALLBACK")
        self.assertTrue(r["fallback_exact_pass"])
    def test_real_failure_accounting(self):
        def fail(*args): raise TimeoutError()
        r=evaluate_case(case(), key="mock", live=True, extractor=fail)
        s=summarize([r])
        self.assertEqual(s["live_eligible"], 1)
        self.assertEqual(s["live_pass"], 0)
        self.assertEqual(s["end_to_end_pass"], 1)
    def test_gate(self):
        c=case(); c.update(customer_input="Gas leak", expected_route="safety_escalation", expected_keys="")
        def forbidden(*args): self.fail("Gate invoked model")
        r=evaluate_case(c, key="mock", live=True, extractor=forbidden)
        self.assertEqual(r["ai_status"], "DETERMINISTIC_GATE")
        self.assertTrue(r["ai_exact_pass"])
    def test_dataset_validation(self):
        buf=io.StringIO(); writer=csv.DictWriter(buf,fieldnames=sorted(REQUIRED))
        writer.writeheader()
        for i in range(50):
            c=case(); c["case_id"]=f"EV{i+1:03}"; writer.writerow(c)
        rows,digest=read_cases(buf.getvalue().encode())
        self.assertEqual(len(rows),50)
        self.assertEqual(len(digest),64)
        with self.assertRaises(ValueError): read_cases(b"case_id\nEV001\n")

if __name__ == "__main__": unittest.main()
