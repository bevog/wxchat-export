from __future__ import annotations

import unittest

from wxchat_export.text_utils import (
    classify_message,
    clean_system_message,
    extract_appmsg_type,
    sanitize_filename_component,
    strip_chatroom_sender_prefix,
    summarize_appmsg,
)


class TextUtilsTests(unittest.TestCase):
    def test_extract_appmsg_type(self) -> None:
        xml = "<msg><appmsg><type>57</type></appmsg></msg>"
        self.assertEqual(extract_appmsg_type(xml), 57)

    def test_clean_system_message_strips_markup(self) -> None:
        raw = "<sysmsg>Hello<br/>World</sysmsg>"
        self.assertEqual(clean_system_message(raw), "Hello\nWorld")

    def test_classify_message_appmsg(self) -> None:
        kind, text = classify_message(49, "<msg><appmsg><type>6</type><title>report.pdf</title></appmsg></msg>")
        self.assertEqual(kind, "file")
        self.assertEqual(text, "[文件] report.pdf")

    def test_classify_message_link_uses_title(self) -> None:
        xml = "<msg><appmsg><type>5</type><title>OpenAI</title><des>Research</des></appmsg></msg>"
        kind, text = classify_message(49, xml)
        self.assertEqual(kind, "link")
        self.assertIn("OpenAI", text)
        self.assertIn("Research", text)

    def test_classify_message_strips_chatroom_prefix(self) -> None:
        kind, text = classify_message(
            1,
            "wxid_friend:\nhello group",
            sender_username="wxid_friend",
            is_chatroom=True,
        )
        self.assertEqual(kind, "text")
        self.assertEqual(text, "hello group")

    def test_strip_chatroom_sender_prefix(self) -> None:
        self.assertEqual(
            strip_chatroom_sender_prefix("wxid_abc:\nnihao", "wxid_abc"),
            "nihao",
        )
        self.assertEqual(
            strip_chatroom_sender_prefix("plain text", "wxid_abc"),
            "plain text",
        )

    def test_summarize_quote(self) -> None:
        xml = "<msg><appmsg><type>57</type><title>earlier message</title></appmsg></msg>"
        self.assertEqual(summarize_appmsg("quote", "[引用消息]", xml), "[引用] earlier message")

    def test_sanitize_filename_component(self) -> None:
        self.assertEqual(sanitize_filename_component('A/B:C*D?'), "A_B_C_D_")


if __name__ == "__main__":
    unittest.main()
