"""Source-aligned cardinal spelling, followed by strict numeric preservation.

This is formatting repair for an equivalent count beside the same known unit.
It does not infer dates, ordinals, decimals, names or unsupported quantities.
"""

import re
import unicodedata
from collections import Counter, defaultdict

VERSION = "source-aligned-cardinals-ordinals-v2"
WORDS = {"một": "1", "hai": "2", "ba": "3", "bốn": "4", "năm": "5",
         "sáu": "6", "bảy": "7", "tám": "8", "chín": "9", "mười": "10"}
UNITS = ("công ty", "người dùng", "nhân viên", "tin nhắn", "tài khoản", "đơn hàng",
         "thiết bị", "ứng dụng", "cuộc hội thoại", "kết nối", "người", "kênh", "lần",
         "ngày", "tháng", "năm", "giờ", "phút", "máy", "email", "trang", "fanpage",
         "đồng", "triệu", "tỷ", "nghìn", "usd", "vnd")
_UNIT_PATTERN = "|".join(re.escape(unit).replace(r"\ ", r"\s+") for unit in sorted(UNITS, key=len, reverse=True))
_NUMBER_WORDS = (*WORDS, "mốt", "tư", "lăm", "mươi", "trăm", "nghìn", "ngàn", "triệu", "tỷ", "linh", "lẻ")
_WRITTEN = rf"(?:{'|'.join(WORDS)})(?:\s+(?:{'|'.join(_NUMBER_WORDS)}))*"
_VALUE_PATTERN = rf"[+-]?\d+(?:[.,:/-]\d+)*|{_WRITTEN}"
_NUMBERS = re.compile(r"[+-]?\d+(?:[.,:/-]\d+)*")
_QUANTITY = re.compile(rf"(?<![\w.,:/+\-])(?P<number>{_VALUE_PATTERN})(?![\w.,:/+\-])\s+(?P<unit>{_UNIT_PATTERN})(?!\w)", re.I)
_ORDINAL = re.compile(rf"\bthứ\s+(?P<number>{_VALUE_PATTERN})(?![\w.,:/+\-])", re.I)


def _value(form):
    form = " ".join(form.lower().split())
    return WORDS.get(form, form if _NUMBERS.fullmatch(form) else "written:" + form)


def _mentions(text):
    """Typed numeric spans; never read the last word of a compound as its value."""
    text = unicodedata.normalize("NFC", text)
    ordinals = []
    for match in _ORDINAL.finditer(text):
        form = match["number"]
        end = match.end("number")
        # 'thứ ba năm 2025' names a weekday/ordinal followed by a calendar year.
        if form.lower().endswith(" năm") and re.match(r"\s+\d", text[end:]):
            end -= len(" năm")
            form = text[match.start("number"):end]
        ordinals.append({"start": match.start("number"), "end": end, "form": form,
                         "value": _value(form), "unit": "ordinal:thứ"})
    mentions = list(ordinals)
    for match in _QUANTITY.finditer(text):
        if any(match.start("number") < row["end"] and match.end("number") > row["start"] for row in ordinals):
            continue
        # A partial regex match inside an unsupported large written number is unsafe.
        previous = re.search(r"(\w+)\s+$", text[:match.start("number")])
        if previous and previous[1].lower() in _NUMBER_WORDS:
            continue
        if re.search(r"\btrăm\s+không\s+$", text[:match.start("number")], re.I):
            continue
        mentions.append({"start": match.start("number"), "end": match.end("number"),
                         "form": match["number"], "value": _value(match["number"]),
                         "unit": " ".join(match["unit"].lower().split())})
    return mentions


def numeric_tokens(text):
    """Preserve multiplicity, signs, leading zeros and compound separators."""
    return Counter(_NUMBERS.findall(unicodedata.normalize("NFC", text)))


def counted_values(text):
    """Known count/unit pairs also detect a changed written-out count or unit."""
    return Counter((m["value"], m["unit"]) for m in _mentions(text))


def numbers_preserved(original, rewritten):
    if numeric_tokens(original) != numeric_tokens(rewritten):
        return False
    source, output = counted_values(original), counted_values(rewritten)
    if source - output:
        return False
    # A previously unrecognized source context may become a spelled-out unit
    # ('1th' -> '1 tháng'). Bind it to a spare original literal, never a new value.
    spare = numeric_tokens(original)
    for mention in _mentions(original):
        if _NUMBERS.fullmatch(mention["form"]):
            spare[mention["form"]] -= 1
    extras = Counter()
    for (value, unit), count in (output - source).items():
        extras[value] += count
    return not (extras - spare)


def canonicalize_cardinals(original, rewritten):
    """Return an equivalent count to its original spelling only at a known unit.

    Unknown contexts, values, mixed source spellings and excess count mentions
    remain unmodified. The caller must subsequently compare numeric multisets.
    """
    original = unicodedata.normalize("NFC", original)
    rewritten = unicodedata.normalize("NFC", rewritten)
    allowed = defaultdict(list)
    for match in _mentions(original):
        if match["value"] not in set(WORDS.values()):
            continue
        allowed[(match["value"], match["unit"])].append(match["form"].lower())
    occurrences = defaultdict(list)
    for match in _mentions(rewritten):
        occurrences[(match["value"], match["unit"])].append(match)
    replacements = []
    for key, matches in occurrences.items():
        forms = allowed.get(key, [])
        if not forms or len(set(forms)) != 1 or len(matches) != len(forms):
            continue
        for match in matches:
            if match["form"].lower() == forms[0]:
                continue
            replacements.append({"start": match["start"], "end": match["end"],
                "before": match["form"], "after": forms[0], "unit": key[1], "value": key[0]})
    # Replacing only the number token leaves entities, negation and qualifiers intact.
    for item in sorted(replacements, key=lambda row: row["start"], reverse=True):
        rewritten = rewritten[:item["start"]] + item["after"] + rewritten[item["end"]:]
    return rewritten, sorted(replacements, key=lambda row: row["start"])
