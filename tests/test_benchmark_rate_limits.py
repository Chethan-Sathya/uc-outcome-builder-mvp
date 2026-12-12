import unittest
from types import SimpleNamespace
from benchmark_runner import PacedExtractor, retry_after_seconds, run_batch

class Limited(Exception):
    status_code = 429
    def __init__(self, hint):
        self.response = SimpleNamespace(headers={"retry-after": str(hint)})

class Clock:
    def __init__(self): self.t = 0
    def now(self): return self.t
    def sleep(self, seconds): self.t += seconds

def case(i):
    return dict(case_id=f"EV{i:03}", stratum="Clear", customer_input="AC servicing",
                city="Bengaluru", genuine_need="Yes", expected_route="confirm",
                expected_keys="ac_service", simulate_ai_failure="No", reference_approval="Draft")

class RateLimitTests(unittest.TestCase):
    def test_pacing(self):
        clock=Clock()
        p=PacedExtractor(lambda *a: ("extract", ["ac_service"]), interval=10,
                         clock=clock.now, sleep=clock.sleep)
        p("a"); p("b")
        self.assertEqual(clock.t,10)
        self.assertEqual(p.attempts,2)
    def test_retry(self):
        clock=Clock(); calls=[]
        def extract(*a):
            calls.append(1)
            if len(calls)==1: raise Limited(20)
            return "extract", ["ac_service"]
        p=PacedExtractor(extract, clock=clock.now, sleep=clock.sleep)
        self.assertEqual(p("a")[0],"extract")
        self.assertEqual(clock.t,20)
        self.assertEqual(p.rate_limits,1)
    def test_long_cooldown(self):
        clock=Clock()
        def extract(*a): raise Limited(120)
        p=PacedExtractor(extract, clock=clock.now, sleep=clock.sleep)
        with self.assertRaises(Limited): p("a")
        self.assertEqual(p.attempts,1)
        self.assertEqual(p.next_at,120)
    def test_resume(self):
        clock=Clock()
        p=PacedExtractor(lambda *a: ("extract", ["ac_service"]), clock=clock.now, sleep=clock.sleep)
        rows=[]; cases=[case(1),case(2),case(3)]
        run_batch(cases,rows,"mock","mock",True,p,limit=1)
        run_batch(cases,rows,"mock","mock",True,p,limit=2)
        self.assertEqual([r["case_id"] for r in rows],["EV001","EV002","EV003"])
        self.assertEqual(p.attempts,3)
    def test_pause_on_429(self):
        clock=Clock()
        def extract(*a): raise Limited(120)
        p=PacedExtractor(extract, clock=clock.now, sleep=clock.sleep)
        rows=[]
        self.assertTrue(run_batch([case(1),case(2)],rows,"mock","mock",True,p))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["error_category"],"HTTP_429")
    def test_retry_after(self):
        self.assertEqual(retry_after_seconds(Limited(30)),30)

if __name__ == "__main__": unittest.main()
