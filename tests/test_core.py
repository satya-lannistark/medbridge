import unittest,json
from unittest.mock import patch
from pathlib import Path
from lab.core import run
class CoreTests(unittest.TestCase):
    def test_numeric_and_rejection(self):
        r=run(json.loads(Path("data/synthetic/example.json").read_text()))
        self.assertEqual(len(r["omop_staging"]),2)
        self.assertEqual(r["omop_staging"][0]["value_as_number"],12.3)
        self.assertEqual(r["omop_staging"][0]["measurement_concept_id"],0)
        self.assertEqual(len(r["rejected"]),1)
        self.assertEqual(len(r["lineage"]),2)
    def test_reject_real_like_id(self):
        with self.assertRaises(ValueError):run({"message":"PID|1||123"})

    def test_optional_draft_does_not_change_mapping(self):
        data=json.loads(Path("data/synthetic/example.json").read_text())
        baseline=run(data)
        data["use_local_model"]=True
        with patch("lab.core.complete",return_value="fixture draft"):
            result=run(data)
        self.assertEqual(result["unverified_mapping_draft"],"fixture draft")
        self.assertEqual(result["omop_staging"],baseline["omop_staging"])
