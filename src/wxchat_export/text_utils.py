from __future__ import annotations

import html
import json
import re
from datetime import datetime

TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"[ \t]+")
APPMSG_TYPE_RE = re.compile(r"<appmsg\b.*?<type>(\d+)</type>.*?</appmsg>", re.I | re.S)
CHATROOM_SENDER_PREFIX_RE = re.compile(
    r"^(?P<sender>[A-Za-z0-9_@.-]{2,64}):\s*(?:\n|$)",
    re.M,
)
XML_TAG_VALUE_RE = re.compile(
    r"<(?P<tag>title|des|url|displayname|content)>(?P<value>.*?)</(?P=tag)>",
    re.I | re.S,
)

LOCAL_TYPE_PLACEHOLDERS = {
    3: ("image", "[图片]"),
    34: ("voice", "[语音消息]"),
    42: ("contact_card", "[名片]"),
    43: ("video", "[视频]"),
    47: ("emoji", "[动画表情]"),
    48: ("location", "[位置]"),
    50: ("call", "[通话]"),
    81604378673: ("chat_history", "[聊天记录]"),
    154618822705: ("mini_program", "[小程序]"),
    244813135921: ("quote", "[引用消息]"),
    266287972401: ("pat", "[拍一拍]"),
    8594229559345: ("red_packet", "[红包]"),
    8589934592049: ("transfer", "[转账]"),
    34359738417: ("file", "[文件]"),
    103079215153: ("file", "[文件]"),
    25769803825: ("file", "[文件]"),
}

APPMSG_TYPE_PLACEHOLDERS = {
    3: ("music", "[音乐]"),
    5: ("link", "[链接卡片]"),
    6: ("file", "[文件]"),
    19: ("chat_history", "[聊天记录]"),
    33: ("mini_program", "[小程序]"),
    36: ("mini_program", "[小程序]"),
    49: ("link", "[链接卡片]"),
    57: ("quote", "[引用消息]"),
    87: ("announcement", "[群公告]"),
    2000: ("transfer", "[转账]"),
    2001: ("red_packet", "[红包]"),
}


def sanitize_filename_component(value: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", value).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:120] or "session"


def clean_text_message(value: str) -> str:
    if not value:
        return ""
    text = html.unescape(value).replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()


def strip_chatroom_sender_prefix(value: str, expected_sender: str | None = None) -> str:
    """Remove the leading `wxid:` prefix WeChat often stores on group message bodies."""
    if not value:
        return value
    match = CHATROOM_SENDER_PREFIX_RE.match(value)
    if not match:
        return value
    sender = match.group("sender")
    if expected_sender and sender != expected_sender:
        # Still strip when the first line looks like a WeChat id / @chatroom member token.
        if not (
            sender.startswith("wxid_")
            or sender.endswith("@chatroom")
            or sender.startswith("gh_")
            or "@" in sender
        ):
            return value
    return value[match.end() :].lstrip("\n")


def clean_system_message(value: str) -> str:
    if not value:
        return "[系统消息]"
    text = html.unescape(value)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = TAG_RE.sub("", text)
    text = WHITESPACE_RE.sub(" ", text)
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(line for line in lines if line)
    return text or "[系统消息]"


def extract_appmsg_type(message_content: str, compress_content: str = "") -> int | None:
    for raw in (message_content, compress_content):
        if not raw:
            continue
        decoded = html.unescape(raw)
        match = APPMSG_TYPE_RE.search(decoded)
        if match:
            return int(match.group(1))
        if "<appmsg>" in decoded or "<type>" in decoded:
            fallback = re.search(r"<type>(\d+)</type>", decoded)
            if fallback:
                return int(fallback.group(1))
    return None


def _extract_xml_fields(raw: str) -> dict[str, str]:
    decoded = html.unescape(raw or "")
    fields: dict[str, str] = {}
    for match in XML_TAG_VALUE_RE.finditer(decoded):
        tag = match.group("tag").lower()
        value = TAG_RE.sub("", match.group("value"))
        value = html.unescape(value).strip()
        value = WHITESPACE_RE.sub(" ", value.replace("\r\n", "\n").replace("\r", "\n"))
        if value and tag not in fields:
            fields[tag] = value
    return fields


def summarize_appmsg(kind: str, fallback: str, message_content: str, compress_content: str = "") -> str:
    fields: dict[str, str] = {}
    for raw in (message_content, compress_content):
        if not raw:
            continue
        extracted = _extract_xml_fields(raw)
        for key, value in extracted.items():
            fields.setdefault(key, value)

    title = fields.get("title") or fields.get("content") or ""
    description = fields.get("des") or ""
    display_name = fields.get("displayname") or ""

    if kind == "quote":
        quoted = title or description
        if quoted:
            return f"[引用] {quoted}"
        return fallback

    if kind in {"link", "music", "mini_program", "file", "announcement"}:
        label = fallback.strip("[]") or kind
        parts = [part for part in (title, description, display_name) if part]
        if parts:
            # Prefer title; keep one short supporting snippet when useful.
            primary = parts[0]
            secondary = next((part for part in parts[1:] if part != primary), "")
            if secondary and len(primary) < 80:
                return f"[{label}] {primary} — {secondary}"
            return f"[{label}] {primary}"
        return fallback

    if title:
        return f"{fallback} {title}".strip()
    return fallback


def classify_message(
    local_type: int,
    message_content: str,
    compress_content: str = "",
    *,
    sender_username: str | None = None,
    is_chatroom: bool = False,
) -> tuple[str, str]:
    if local_type == 1:
        text = clean_text_message(message_content)
        if is_chatroom:
            text = strip_chatroom_sender_prefix(text, sender_username)
            text = text.strip()
        return "text", text or "[文本消息]"
    if local_type == 10000:
        return "system", clean_system_message(message_content)

    appmsg_type = None
    if local_type == 49 or "<appmsg" in html.unescape(message_content or ""):
        appmsg_type = extract_appmsg_type(message_content, compress_content)
        if appmsg_type is not None and appmsg_type in APPMSG_TYPE_PLACEHOLDERS:
            kind, fallback = APPMSG_TYPE_PLACEHOLDERS[appmsg_type]
            return kind, summarize_appmsg(kind, fallback, message_content, compress_content)
        return "appmsg", summarize_appmsg("link", "[链接卡片]", message_content, compress_content)

    if local_type in LOCAL_TYPE_PLACEHOLDERS:
        kind, fallback = LOCAL_TYPE_PLACEHOLDERS[local_type]
        if kind in {"quote", "file", "mini_program", "chat_history"}:
            return kind, summarize_appmsg(kind, fallback, message_content, compress_content)
        return kind, fallback
    return "unknown", "[未知消息]"


def format_timestamp(timestamp: int) -> str:
    if not timestamp:
        return "1970-01-01 00:00:00"
    value = timestamp / 1000 if timestamp > 10_000_000_000 else timestamp
    return datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")


def json_dumps(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True)
