"""ISBN-10 / ISBN-13 normalization and checksum validation.

Users paste ISBNs with hyphens, spaces, or spreadsheet quotes (="978...").
Everything is reduced to digits (plus a final X for ISBN-10), checked with the
standard weighted checksum, and converted between 10 and 13 digits so the
database can store both forms with no guesswork. 979-prefixed ISBN-13s have no
ISBN-10 equivalent, so their isbn10 value is None.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class IsbnPair:
    isbn10: str | None
    isbn13: str


def _isbn10_check_digit(first_nine: str) -> str:
    total = sum((10 - index) * int(digit) for index, digit in enumerate(first_nine))
    remainder = total % 11
    check = (11 - remainder) % 11
    return "X" if check == 10 else str(check)


def _isbn13_check_digit(first_twelve: str) -> str:
    total = sum(
        (1 if index % 2 == 0 else 3) * int(digit) for index, digit in enumerate(first_twelve)
    )
    return str((10 - total % 10) % 10)


def _clean(raw: str) -> str:
    text = raw.strip()
    # Spreadsheet exports sometimes wrap the value as ="9780306406157".
    text = text.replace('="', "").replace('"', "")
    text = re.sub(r"[\s-]", "", text)
    return text.upper()


def normalize_isbn(raw: str) -> IsbnPair:
    """Validate an ISBN-10/13 and return both canonical forms.

    Raises ValueError with a short explanation when the value is not an ISBN.
    """
    clean = _clean(raw)
    if len(clean) == 10:
        if not re.fullmatch(r"\d{9}[\dX]", clean):
            raise ValueError("ISBN-10 must be 9 digits followed by a digit or X.")
        if _isbn10_check_digit(clean[:9]) != clean[9]:
            raise ValueError("ISBN-10 checksum is invalid.")
        isbn10 = clean
        body = "978" + clean[:9]
        isbn13 = body + _isbn13_check_digit(body)
        return IsbnPair(isbn10=isbn10, isbn13=isbn13)

    if len(clean) == 13:
        if not re.fullmatch(r"\d{13}", clean):
            raise ValueError("ISBN-13 must contain only digits.")
        if _isbn13_check_digit(clean[:12]) != clean[12]:
            raise ValueError("ISBN-13 checksum is invalid.")
        isbn13 = clean
        if not clean.startswith("978"):
            return IsbnPair(isbn10=None, isbn13=isbn13)
        first_nine = clean[3:12]
        return IsbnPair(isbn10=first_nine + _isbn10_check_digit(first_nine), isbn13=isbn13)

    raise ValueError("ISBN must have 10 or 13 digits (hyphens and spaces are fine).")
