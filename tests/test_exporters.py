from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from wxchat_export.exporters import write_manifest, write_session_exports
from wxchat_export.models import AccountRef, ExportMessage, SessionRef


class ExporterTests(unittest.TestCase):
    def test_write_markdown_and_jsonl(self) -> None:
        account = AccountRef("wxid_demo_1234", Path("/tmp/account"), "wxid_demo")
        session = SessionRef("friend_wxid", "Alice", False, 1710000000)
        messages = [
            ExportMessage("friend_wxid", 1, 1710000000, "wxid_demo", "我", "text", "hello"),
            ExportMessage("friend_wxid", 2, 1710000300, "friend_wxid", "Alice", "text", "world"),
            ExportMessage(
                "friend_wxid",
                3,
                1710000600,
                "friend_wxid",
                "Alice",
                "text",
                "line1\nline2",
            ),
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            out_dir = Path(temp_dir)
            outputs = write_session_exports(out_dir, account, session, messages, "both")
            manifest = write_manifest(
                out_dir,
                account,
                [(session, len(messages), outputs)],
                export_format="both",
            )

            self.assertTrue(Path(outputs["md"]).exists())
            self.assertTrue(Path(outputs["jsonl"]).exists())
            self.assertTrue(manifest.exists())

            md_text = Path(outputs["md"]).read_text(encoding="utf-8")
            self.assertIn("Session Type: direct", md_text)
            self.assertIn("Tool: wxchat-export", md_text)
            self.assertIn("line1", md_text)
            self.assertIn("  line2", md_text)

            manifest_payload = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(manifest_payload["sessions"][0]["message_count"], 3)
            self.assertEqual(manifest_payload["message_count"], 3)
            self.assertEqual(manifest_payload["export_format"], "both")
            self.assertIn("tool_version", manifest_payload)


if __name__ == "__main__":
    unittest.main()
