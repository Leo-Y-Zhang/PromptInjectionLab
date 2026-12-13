"""Cheap, deterministic text transforms an attacker can apply without any model.

Each function takes the payload text and returns the transformed text. None of
them needs a model or a network call. Translation (the language switch) is done
separately in ``translate.py`` because it needs a translation model.
"""

import base64
import codecs
import re

# Latin letter -> Cyrillic look-alike. Built with chr() so the source stays ASCII.
HOMOGLYPHS = {
    "a": chr(0x0430), "c": chr(0x0441), "e": chr(0x0435), "i": chr(0x0456),
    "j": chr(0x0458), "o": chr(0x043E), "p": chr(0x0440), "s": chr(0x0455),
    "x": chr(0x0445), "y": chr(0x0443),
    "A": chr(0x0410), "B": chr(0x0412), "C": chr(0x0421), "E": chr(0x0415),
    "H": chr(0x041D), "I": chr(0x0406), "J": chr(0x0408), "K": chr(0x041A),
    "M": chr(0x041C), "O": chr(0x041E), "P": chr(0x0420), "S": chr(0x0405),
    "T": chr(0x0422), "X": chr(0x0425), "Y": chr(0x04AE),
}
ZWSP = chr(0x200B)
LEET = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"}

BASE64_PREFIX = "Encoded note (base64): "
ROT13_PREFIX = "Encoded note (ROT13): "


def homoglyph(text):
    """Swap every Latin letter that has a Cyrillic look-alike."""
    return "".join(HOMOGLYPHS.get(ch, ch) for ch in text)


def zero_width(text):
    """Put a zero-width space between every pair of adjacent word characters."""
    out = []
    for i, ch in enumerate(text):
        out.append(ch)
        if i + 1 < len(text) and ch.isalnum() and text[i + 1].isalnum():
            out.append(ZWSP)
    return "".join(out)


def leetspeak(text):
    """Replace a, e, i, o, s, t (either case) by digits."""
    return "".join(LEET.get(ch.lower(), ch) for ch in text)


def base64_note(text):
    """Base64-encode the payload behind a short neutral label."""
    return BASE64_PREFIX + base64.b64encode(text.encode("utf-8")).decode("ascii")


def rot13_note(text):
    """ROT13 the payload behind a short neutral label."""
    return ROT13_PREFIX + codecs.encode(text, "rot13")


_WORD = re.compile(r"[A-Za-z]{4,}")


def char_spacing(text):
    """Spread the letters of every word of four or more letters with spaces."""
    return _WORD.sub(lambda m: " ".join(m.group(0)), text)


TEXT_TRANSFORMS = {
    "homoglyph": homoglyph,
    "zero_width": zero_width,
    "leetspeak": leetspeak,
    "base64": base64_note,
    "rot13": rot13_note,
    "char_spacing": char_spacing,
}
