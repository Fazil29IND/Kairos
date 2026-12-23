"""Unit tests for Phase D shadow_v4 reader and 5-module external registry."""
from __future__ import annotations

import unittest

from llm.shadow_v4 import chunk_passage, find_unverified_buzzwords, shadow_diff
from modules.registry import assemble_matrix, import_manual_csv, validate_module_payload


class ModulesAndShadowTests(unittest.TestCase):
    def test_expanded_buzzwords_and_chunking(self):
        ev = {
            "P1": {"kind": "slide", "text": "Our agentic RAG pipeline uses an LLM for routing."},
            "P2": {"kind": "slide", "text": "A volunteer books one pickup."},
        }
        hits = find_unverified_buzzwords(ev, [])
        self.assertEqual(len(hits), 1)
        self.assertIn("LLM", hits[0]["terms"])
        self.assertIn("agentic", hits[0]["terms"])
        chunks = chunk_passage("a" * 2500, max_chars=1200, overlap=200)
        self.assertEqual(len(chunks), 3)
        diff = shadow_diff(3, 2, hits)
        self.assertEqual(diff["delta"], -1)
        self.assertFalse(diff["replaces_v3"])

    def test_module_registry_validates_and_never_imputes(self):
        csv_text = "team,score,citations,justification,flags\nTeam #001,4,repo:L10;test:T1,Clean modular code,none\n"
        payload = import_manual_csv("codebase", csv_text)
        self.assertEqual(validate_module_payload(payload), [])
        merged = assemble_matrix([payload])
        self.assertFalse(merged["complete"])
        self.assertIn("Team #001:idea", merged["missing"])
        self.assertIsNone(merged["matrix"]["Team #001"]["idea"])


if __name__ == "__main__":
    unittest.main()
