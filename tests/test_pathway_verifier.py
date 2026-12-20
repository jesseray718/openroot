import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))
import verify_pathway_ledger as v

class PathwayVerifierTests(unittest.TestCase):
    def test_fixture_and_tamper_detection(self):
        fixture = Path(__file__).resolve().parent / "fixtures" / "sample_pathways.jsonl"
        rows = [json.loads(l) for l in fixture.read_text(encoding="utf-8").splitlines() if l.strip()]
        ok, errs = v.verify_rows(rows)
        self.assertTrue(ok, f"expected intact fixture, got: {errs}")

        tampered_ans = json.loads(json.dumps(rows))
        tampered_ans[-1]["answer"] = tampered_ans[-1]["answer"] + " [tampered]"
        ok2, errs2 = v.verify_rows(tampered_ans)
        self.assertFalse(ok2)
        self.assertTrue(any("answer_hash" in e or "ph digest" in e for e in errs2))

        tampered_link = json.loads(json.dumps(rows))
        tampered_link[-1]["prev"] = "f" * 64
        ok3, errs3 = v.verify_rows(tampered_link)
        self.assertFalse(ok3)
        self.assertTrue(any("prev mismatch" in e for e in errs3))

if __name__ == "__main__":
    unittest.main()
