"""Unit tests for Phase E local SQLite store (scrypt RBAC, immutable ballots, appeals) & anchor."""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from storage.local_store import LocalStore
from tools.anchor_audit import build_anchor


class StorageAndAnchorTests(unittest.TestCase):
    def test_sqlite_rbac_ballot_uniqueness_and_appeals(self):
        with tempfile.TemporaryDirectory() as td:
            store = LocalStore(Path(td) / "kairos.db")
            try:
                store.create_user("judge1", "judge", "correct-horse-battery")
                self.assertIsNone(store.login("judge1", "wrong-passphrase"))
                sess = store.login("judge1", "correct-horse-battery")
                self.assertIsNotNone(sess)
                self.assertIsNotNone(store.check_session(sess["session_token"], required_roles={"judge"}))
                self.assertIsNone(store.check_session(sess["session_token"], required_roles={"organizer"}))

                rec = {
                    "team": "Team #001",
                    "judge": "J001",
                    "pitch": 4,
                    "delivery": 3,
                    "timestamp": "01:12",
                    "justification": "Clear demo sequence.",
                    "reason": "",
                }
                r1 = store.lock_ballot(rec)
                self.assertEqual(len(r1["receipt_sha256"]), 64)
                with self.assertRaises(sqlite3.IntegrityError):
                    store.lock_ballot(rec)

                appeal_id = store.open_appeal("Team #001", "pitch", "judge1", "Check timestamp 00:20")
                store.resolve_appeal(appeal_id, "Reviewed and documented.")
            finally:
                store.close()

    def test_anchor_receipt_verifies_archived_pilot(self):
        receipt = build_anchor(Path(__file__).resolve().parents[1] / "archive/reports", hmac_key="test-key")
        self.assertEqual(receipt["verified_records"], 24)
        self.assertEqual(receipt["event_status"], "HOLD")
        self.assertIn("hmac_sha256", receipt)


if __name__ == "__main__":
    unittest.main()
