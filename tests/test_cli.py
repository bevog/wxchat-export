from __future__ import annotations

import unittest
from io import StringIO
from unittest import mock

from wxchat_export.cli import build_parser, main


class CliTests(unittest.TestCase):
    def test_parser_exposes_db_key_and_help(self) -> None:
        parser = build_parser()
        help_text = parser.format_help()
        self.assertIn("Export local WeChat chat history", help_text)

        export_help = None
        for action in parser._subparsers._group_actions:  # noqa: SLF001
            choices = getattr(action, "choices", None) or {}
            if "export" in choices:
                export_help = choices["export"].format_help()
                break
        self.assertIsNotNone(export_help)
        assert export_help is not None
        self.assertIn("--db-key", export_help)
        self.assertIn("64-character hex database key", export_help)

    def test_version_flag(self) -> None:
        parser = build_parser()
        with self.assertRaises(SystemExit) as raised:
            parser.parse_args(["--version"])
        self.assertEqual(raised.exception.code, 0)

    def test_accounts_missing_root_returns_error(self) -> None:
        with mock.patch("sys.stderr", new=StringIO()):
            code = main(["accounts", "--root", "/tmp/wxchat-export-missing-root"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
