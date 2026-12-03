from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from wxchat_export.models import AccountRef
from wxchat_export.parser import WeChatRepository


class ParserTests(unittest.TestCase):
    def test_probe_fails_clearly_without_message_dbs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            account_dir = Path(temp_dir)
            (account_dir / "db_storage/session").mkdir(parents=True)
            (account_dir / "db_storage/message").mkdir(parents=True)
            account = AccountRef("wxid_demo_1234", account_dir, "wxid_demo")
            sqlcipher = mock.Mock()
            sqlcipher.probe.return_value = None
            repo = WeChatRepository(account, "0" * 64, sqlcipher)

            with self.assertRaises(RuntimeError) as raised:
                repo.probe()
            self.assertIn("No message_*.db", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
