"""Quote-support checks for the seven step fields, and the matcher the motion check shares.

``docs/design/DELTA_value_in_quote_step_fields.md`` §5 — the author's rulings of 2026-10-26:

1. **Literal fields** (``target_space``, ``surface_registration``, ``target_surface``,
   ``intensity_normalization.convention``, ``temporal_standardization.method``): the value is
   supported when **an alias of the returned value, taken whole, occurs in the repaired quote**. Until
   D4 (2026-11-26) the prompt asked the model for canonical tokens (``extractor.py`` "Canonical
   values: ..."), so a value-in-quote test would have rejected correct extractions — 7 to 8 on the
   stored record. Since D4 the model returns the paper's words and the member beside them. For
   such an answer :func:`term_from_quote` reads every term that has a member, and a value that
   still comes as the member's token is kept where an alias of it is in the quote: this
   ruling's test, which until then was asked of a tool-shaped value only (2026-11-09).
2. **Numeric fields** (``resolution_mm``, ``intensity_normalization.value``): the value's number occurs
   in the quote, **digit-exact** — equal as numbers with no tolerance ("3" and "3.0" are the same
   number; "3" is not supported by "30" or "3.5"; "1,000" is 1000).
3. ``temporal_standardization.method`` gets its table (``synonym_resolver.TS_METHOD_SYNONYMS``, build
   2 §4c, built 2026-10-26 for this check), and the check runs on the span resolver's repaired text:
   :func:`tokens` normalises through ``normalize_with_offset_map``, which is what repairs line-break
   hyphenation (liu_2013's "normal-\\nized").
4. **Aliases are never split into first-use variants here.** Split, ``MNI152 (FSL)`` would yield a bare
   ``MNI152`` and a quote saying only MNI152 would support ``MNI152NLin6Asym``.
5. The word-form matcher is **digit-exact**: a token containing a digit must match exactly; word forms
   are tolerated for alphabetic tokens only (``realignment`` / ``realigned``). ``motion_guard`` uses
   the same matcher, tightened in the same change (0 of 160 resolved motion draws change).
6. A rejected value is ``MissingFromPaper`` with reason :data:`VALUE_UNSUPPORTED`, a member of
   ``cobidas._UNVERIFIABLE_GAP_BASES``, so it renders *examined; could not verify*, never *not reported*.

Which aliases count as "an alias of the returned value":

* a value the resolver mapped to a canonical member → that member's table entry (the member's own
  token is included, since it is a name of the value);
* an ``underspecified`` value that holds a family term of the 2026-10-26 lists ("MNI",
  "FreeSurfer") → the terms of that list; one that holds only a family name added by D2c ("MSM",
  "fs_LR", "CompCor") → the value itself, as an unrecognized one (``_family_term_supported``);
* an ``unrecognized`` value (free text the table does not know) → the value itself, whole.

Everything here is pure and firewall-clean: no KB, no model, only the model's value and the text the
resolver located.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from extractor_mvp.coverage_fields import (
    COVERAGE_BAND_FIELDS,
    COVERAGE_BOOL_FIELDS,
    COVERAGE_LIST_FIELDS,
    COVERAGE_NUMBER_LIST_FIELDS,
    COVERAGE_NUMERIC_FIELDS,
    COVERAGE_SUPPORT_TABLES,
    COVERAGE_TEXT_FIELDS,
    PERFORMED_PHRASES,
    block_refuses,
    member_the_alone_rule_stops,
)
from extractor_mvp.span_resolver import (
    _first_use_variants,
    _hyphenation_drop_indices,
    _measurement_ws_drop_indices,
    normalize_with_offset_map,
)
from extractor_mvp.synonym_resolver import (
    FAMILY_NAME_ENTRIES,
    INTENSITY_CONVENTION_SYNONYMS,
    SURFACE_REGISTRATION_SYNONYMS,
    SURFACE_REGISTRATION_UNDERSPECIFIED,
    TARGET_SPACE_SYNONYMS,
    TARGET_SPACE_UNDERSPECIFIED,
    TARGET_SURFACE_SYNONYMS,
    TARGET_SURFACE_UNDERSPECIFIED,
    TS_METHOD_SYNONYMS,
    repair_text,
)

#: Reason base for a step-field value the quote does not support (ruling 6).
VALUE_UNSUPPORTED = "value_unsupported_by_quote"

#: The five Literal fields, by dotted path, with the table and underspecified list that define
#: "an alias of the returned value" (ruling 1). Keyed on the DOTTED path, not the bare field id:
#: ``method`` is the bare id of two fields, and the motion field is deliberately absent here.
SUPPORT_TABLES: dict[str, tuple[dict[str, list[str]], list[str] | None]] = {
    "spatial_normalization.target_space": (TARGET_SPACE_SYNONYMS, TARGET_SPACE_UNDERSPECIFIED),
    "surface_projection.surface_registration": (
        SURFACE_REGISTRATION_SYNONYMS,
        SURFACE_REGISTRATION_UNDERSPECIFIED,
    ),
    "surface_projection.target_surface": (TARGET_SURFACE_SYNONYMS, TARGET_SURFACE_UNDERSPECIFIED),
    "intensity_normalization.convention": (INTENSITY_CONVENTION_SYNONYMS, None),
    "temporal_standardization.method": (TS_METHOD_SYNONYMS, None),
}

#: The two numeric fields (ruling 2).
NUMERIC_FIELDS: frozenset[str] = frozenset(
    {"spatial_normalization.resolution_mm", "intensity_normalization.value"}
)

#: Suffixes stripped once, longest first, only when at least ``_MIN_STEM`` characters remain, and
#: only from alphabetic tokens. Chosen for the word forms seen in preprocessing prose; not a
#: general stemmer.
_SUFFIXES: tuple[str, ...] = ("ation", "ment", "ing", "ies", "ied", "ed", "es", "ly", "s")
_MIN_STEM = 4

#: One number, read the same way wherever a number is read (2026-11-25): in the quote
#: (:func:`number_in_quote`) and in the model's value (``extractor._parse_number``,
#: ``extractor._parse_band``). Before, the two readers disagreed. The value reader deleted every
#: comma ("0,5" was 5.0, "0.5,3" was 0.53) and the quote reader read each side of a comma as a whole
#: number, so the wrong 5.0 was found in "FD > 0,5 mm" and stored. The quote reader also had no
#: number that begins with its decimal point: a correct 0.5 was not found in "FD > .5 mm".
#:
#: The alternatives, in the order they are tried at one place in the text:
#:
#: - ``grouped``: thousands. One to three digits that do not begin with 0, then one or more groups
#:   of exactly three digits, each after a comma ("1,000", "10,000", "1,234,567", "1,000.5"). A
#:   group that begins with 0 may also follow the comma after one space or line break ("1, 000"):
#:   such a group is not a number of its own. Any other group after a space is a second number
#:   ("n = 253, 123 females", "Neuroimage 84, 320-341": the stored quotes that are not held out
#:   hold five such forms, and each is a pair).
#: - ``point``: digits, a decimal point, digits ("0.5", "40.25"). It takes no comma after it:
#:   "0.5,3" is two numbers, as "0.5, 3" is.
#: - ``comma``: digits, a comma, digits, where the comma is not a thousands mark: a decimal comma
#:   ("0,5", "0,25", "3,5"; and "0,125", since a number that begins with 0 has no thousands groups).
#:   A number holds one decimal mark, so three or more parts joined by commas are a list, each part
#:   read on its own ("[49,54,55]"), and so is a part that holds a decimal point ("0,0.1").
#: - ``whole``: digits ("3rd" is 3, "3mm" is 3).
#: - ``dot``: a dot and digits, with no digit before the dot (".5" is 0.5), only where a number can
#:   begin: at the start of the text, or after a space, an opening bracket, a comparison or equals
#:   sign, or a dash ("FD > .5 mm", ">.5mm", "(.01-.1 Hz)"). After a letter, a digit or a closing
#:   bracket the dot ends a sentence or belongs to a name ("were removed.12 The",
#:   "j.neuroimage.2005.02.018"), and the digits after it are a whole number, as they were before.
#:
#: Two readings stay open by construction: "3,125" (exactly three digits after the comma) is 3125
#: even where a paper means 3.125, and a pair written with no space ("[13,14]") is the decimal 13.14.
_NUMBER = re.compile(
    r"""
      (?P<grouped>[1-9]\d{0,2}(?:,\d{3}|,\s0\d{2})+(?!\d)(?:\.\d+)?)
    | (?P<point>\d+\.\d+)
    | (?P<comma>(?<!\d,)\d+,\d+(?!\d)(?![.,]\d))
    | (?P<whole>\d+)
    | (?P<dot>(?<![^\s(\[{<>=\u2264\u2265\u2248~\u00b1\u2212\u2013\u2014-])\.\d+)
    """,
    re.VERBOSE,
)
_GROUP_MARK = re.compile(r"[,\s]")
_LEADING_SIGN = re.compile(r"\s*(-?)")


def tokens(s: str) -> list[str]:
    """Lower-cased, NFKD-folded alphanumeric tokens of the REPAIRED text.

    ``normalize_with_offset_map`` is the span resolver's own normaliser: it folds ligatures and
    drops line-wrap soft hyphens and pypdf's split-measurement whitespace, so a quote mangled by the
    PDF text layer is matched as the resolver would read it.
    """
    return re.findall(r"[a-z0-9]+", normalize_with_offset_map(s.lower())[0])


def _stem(tok: str) -> str:
    # "es" is a plural/verb ending only after a sibilant (matches, boxes); otherwise the ending is
    # "s" and the e belongs to the stem (images -> image, not imag).
    if tok.endswith("es") and not tok[:-2].endswith(("s", "x", "z", "ch", "sh")):
        return tok[:-1] if len(tok) - 1 >= _MIN_STEM else tok
    for suf in _SUFFIXES:
        if tok.endswith(suf) and len(tok) - len(suf) >= _MIN_STEM:
            return tok[: -len(suf)]
    return tok


def token_equivalent(a: str, b: str) -> bool:
    """Two tokens are the same word when equal, or — for ALPHABETIC tokens only — when they are
    inflections of one stem: either both stems are equal (``realignment`` / ``realigned`` →
    ``realign``; ``spatially`` / ``spatial``), or BOTH tokens shed a suffix and their stems share a
    common prefix covering all but one character of the shorter (``coregistration`` → ``coregistr``,
    ``coregistered`` → ``coregister``). A bare prefix is NOT equivalence: ``mode`` is not ``model``.
    A token with a digit in it is an identifier, and identifiers match exactly: ``mni152`` is not
    ``mni152nlin6asym`` and ``spm8`` is not ``spm12`` -- with one directional exception (motion DELTA §4 ruling 5,
    2026-10-26): a letter-ending ``a`` is matched by ``b`` = ``a`` + a digit run (``afni`` / ``afni48``,
    ``spm`` / ``spm12``), the text-layer citation-number artefact, under-claim only. Tokens shorter
    than ``_MIN_STEM`` otherwise match exactly."""
    if a == b:
        return True
    # Ruling 5 of DELTA_value_in_quote_motion.md §4 (2026-10-26, the author): a LETTER-ENDING token may
    # be followed by a digit run in the quote's token. The text layer attaches citation numbers to
    # words ("AFNI48", "Louis45"), and a value may under-claim ("spm" against "spm12"). Under-claim
    # only: never the reverse, and never for a token that ends in a digit -- "spm8" is not "spm12".
    if a and a[-1].isalpha() and len(b) > len(a) and b.startswith(a) and b[len(a) :].isdigit():
        return True
    if any(ch.isdigit() for ch in a) or any(ch.isdigit() for ch in b):
        return False
    if len(a) < _MIN_STEM or len(b) < _MIN_STEM:
        return False
    sa, sb = _stem(a), _stem(b)
    if sa == sb:
        return True
    if sa == a or sb == b:  # at least one token is an uninflected word: no further tolerance
        return False
    short = min(len(sa), len(sb))
    common = 0
    for x, y in zip(sa, sb, strict=False):
        if x != y:
            break
        common += 1
    return common >= _MIN_STEM and common >= short - 1


def _prefix_or_equivalent(a: str, b: str) -> bool:
    """``token_equivalent``, or ``a`` is the start of ``b``: used only for an UNDERSPECIFIED family term,
    so that "MNI152" is supported by a quote whose identifier is "MNI152NLin6Asym". That is the safe
    direction — the value is less specific than its quote — and the reverse is never allowed."""
    return token_equivalent(a, b) or (len(a) >= 3 and b.startswith(a))


def phrase_in_quote(phrase: str, quote: str, *, family_term: bool = False) -> bool:
    """True iff the phrase's tokens occur in the quote as one contiguous run, token-equivalent.

    The phrase is taken WHOLE — no first-use-variant splitting (ruling 4). With ``family_term`` a
    token may also be the start of the quote's token (see :func:`_prefix_or_equivalent`).
    """
    p = tokens(phrase)
    q = tokens(quote)
    if not p or not q or len(p) > len(q):
        return False
    eq = _prefix_or_equivalent if family_term else token_equivalent
    return any(all(eq(p[j], q[i + j]) for j in range(len(p))) for i in range(len(q) - len(p) + 1))


#: 2026-11-09 (the author's item 2): number words, cardinal one to twenty and ordinal first to tenth,
#: read as their digits before a number is matched ("the first four volumes" holds 1 and 4).
NUMBER_WORDS: dict[str, int] = {
    **{
        w: i
        for i, w in enumerate(
            "one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
            "fifteen sixteen seventeen eighteen nineteen twenty".split(),
            start=1,
        )
    },
    **{
        w: i
        for i, w in enumerate(
            "first second third fourth fifth sixth seventh eighth ninth tenth".split(), start=1
        )
    },
}
_NUMBER_WORD = re.compile(
    r"\b(" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")\b", re.IGNORECASE
)


def normalize_number_words(s: str) -> str:
    """Each number word in ``s`` replaced by its digits (see :data:`NUMBER_WORDS`)."""
    return _NUMBER_WORD.sub(lambda m: str(NUMBER_WORDS[m.group(1).lower()]), s)


def _number_value(m: re.Match[str]) -> float:
    token = m.group(0)
    if m.lastgroup == "grouped":
        token = _GROUP_MARK.sub("", token)
    elif m.lastgroup == "comma":
        token = token.replace(",", ".")
    return float(token)


def read_numbers(text: str) -> list[float]:
    """Every number of the text, in order, as :data:`_NUMBER` reads it. No sign is read: "-0.5" is
    0.5 here, as it was before."""
    return [_number_value(m) for m in _NUMBER.finditer(text)]


def leading_number(text: str) -> float | None:
    """The number the text begins with, after an optional minus sign ("0.5 mm" is 0.5, "3rd" is 3,
    "0,5" is 0.5, "1,000" is 1000, ".5 mm" is 0.5); ``None`` when the text begins with no number.
    The value reader's half of :data:`_NUMBER`."""
    sign = _LEADING_SIGN.match(text)
    assert sign is not None  # the pattern matches the empty string
    m = _NUMBER.match(text, sign.end())
    if m is None:
        return None
    return -_number_value(m) if sign.group(1) else _number_value(m)


def number_in_quote(value: float, quote: str) -> bool:
    """True iff a number in the quote equals the value exactly (ruling 2). Thousands separators are
    read as part of the number, and number words as their digits (2026-11-09); no tolerance. A
    comma between digits and a number that begins with its decimal point are read as
    :data:`_NUMBER` says (2026-11-25), which is how the value was read."""
    return value in read_numbers(normalize_number_words(quote))


_SPACED_THOUSANDS = re.compile(r"(?<=\d)[ \u00a0\u2009\u202f](?=\d{3}(?!\d))")


def numbers_stated(text: str) -> set[float]:
    """The numbers a text holds in digits, for the question "is this number there?" that D4
    (2026-11-26) asks of a member the alias table ties to a number (the intensity convention's
    ``phrase@VALUE`` aliases). As :func:`read_numbers` reads them, after thousands set apart by
    a space are joined: "10 000" is 10000, and neither 10 nor 0. A number written out in words
    is not read. Not a general reader: two numbers that happen to stand a space apart, the
    second of three digits, are read as one ("100 250 times" is 100250)."""
    return set(read_numbers(_SPACED_THOUSANDS.sub("", text)))


def _alias_gate(alias: str) -> float | None:
    """The number of a ``phrase@VALUE`` alias, or None for a plain alias."""
    if "@" not in alias:
        return None
    try:
        return float(alias.rpartition("@")[2])
    except ValueError:
        return None


def _alias_text(alias: str) -> str:
    """An intensity-convention alias carries a ``@<value>`` context marker; the number is the
    numeric field's own check, so only the phrase is matched here."""
    return alias.split("@", 1)[0]


def _family_term_supported(
    verbatim: str, entries: list[str], quote: str, own_words: str | None = None
) -> bool:
    """An ``underspecified`` value against its quote.

    A value that holds a family term of the 2026-10-26 lists ("MNI", "FreeSurfer") is supported by
    any term of that list in the quote, or by a longer identifier that begins with one: the
    ruling of that date, unchanged.

    A value that holds only a family NAME added by D2c (2026-11-25, C13: "fs_LR", "MSM",
    "CompCor", "ICBM", "Montreal Neurological Institute") must stand in the quote in its own
    words. That is the check such a value met before D2c, when its status was "unrecognized".
    Read through the older rule, "fs_LR32k" failed on a quote that holds it letter for letter (a
    family term is matched by the start of a token, and "lr" is too short to start one), and
    "MSM" passed on a quote that names only FreeSurfer (the review of D2c).

    The older term is looked for in the whole value, as the resolver that gave the status looked
    for it (``synonym_resolver.resolve_to_literal``). ``own_words`` is the phrase a value of the
    second kind is checked by, where that is not the whole value: a step field cuts a ``@<value>``
    marker off (:func:`_alias_text`), and an older term may stand after the marker."""
    ruled = [c for c in entries if c not in FAMILY_NAME_ENTRIES]
    words = repair_text(verbatim).lower()
    if any(c.lower() in words for c in ruled):
        return any(phrase_in_quote(c, quote, family_term=True) for c in ruled)
    return phrase_in_quote(verbatim if own_words is None else own_words, quote)


def literal_value_supported(
    dotted: str, verbatim: str, resolved: str | None, resolution: str, quote: str
) -> bool:
    """Ruling 1 for one Literal field. See the module docstring for which aliases count."""
    table, underspecified = SUPPORT_TABLES[dotted]
    if resolution == "model_mapped":
        # schema 0.8.0 (C7): the member is the model's reading of the term and no alias of the
        # table confirmed it, so the member's aliases prove nothing here. The paper's words must
        # be in the quote, as for a term the table does not know.
        return phrase_in_quote(_alias_text(verbatim), quote)
    if resolved is not None and resolved in table:
        candidates = [resolved, *table[resolved]]
    elif resolved is not None:
        # A Literal member with no table entry -- ``other`` on every field, and any member a table
        # does not list. "Other" names nothing the quote could carry, so there is no alias to test;
        # the value passes through unchecked. Recorded as a known limit of ruling 1, not a hole
        # the check pretends to close: a spurious ``other`` asserts no specific value.
        return True
    elif resolution == "underspecified":
        # A family term of the 2026-10-26 lists is supported by a term of its list OR by a longer
        # identifier that begins with one: the value is then LESS specific than its quote, which
        # asserts nothing the quote does not. A value that holds only a family name of D2c must
        # stand in the quote in its own words (_family_term_supported).
        return _family_term_supported(
            verbatim,
            [_alias_text(c) for c in underspecified or []],
            quote,
            own_words=_alias_text(verbatim),
        )
    else:
        candidates = [verbatim]
    return any(phrase_in_quote(_alias_text(c), quote) for c in candidates)


def step_value_supported(dotted: str, value: object, quote: str) -> bool | None:
    """The check ``_process_field`` applies to an EXTRACTED step field.

    Returns ``None`` for a field this check does not cover (the motion field has its own; see
    ``motion_guard``), ``True`` when supported, ``False`` when the value must be demoted.
    """
    if dotted in NUMERIC_FIELDS:
        try:
            return number_in_quote(float(value), quote)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return False
    if dotted in SUPPORT_TABLES:
        verbatim = getattr(value, "verbatim", None)
        resolved = getattr(value, "resolved", None)
        resolution = getattr(value, "resolution", "unrecognized")
        if verbatim is None:
            return False
        if not is_tool_name(str(verbatim)):
            return None  # 2026-11-09: a categorical value is judged by the checking pass only
        return literal_value_supported(dotted, str(verbatim), resolved, str(resolution), quote)
    return None


def is_tool_name(value: str) -> bool:
    """2026-11-09 (the author's item 2): literal matching is kept for numbers and TOOL NAMES only. A
    value is a tool name when the frozen tool-shape test says so (motion_guard.is_tool_shaped_frozen:
    a listed tool token, an initialism of two or more capitals that is not an acquisition acronym,
    or a letters-then-digits version token). Everything else -- categories, lists of terms,
    orderings, free descriptions -- is judged by the checking pass only. The test misses tool
    names with no such shape (FreeSurfer, topup); those go to the checking pass too.

    Since D4 (2026-11-26, C7) that holds for an answer with no member slot (a value the
    checking pass supplies, a stored raw value) and for a term that never had a member. In an
    answer that has the slot, a term that has a member is read against its quote whatever its
    shape (:func:`term_from_quote`), and so is one whose member the member check took off
    because the model read otherwise: it is read with the table's member."""
    from extractor_mvp.motion_guard import is_tool_shaped_frozen

    return is_tool_shaped_frozen(value)


# ---------------------------------------------------------------------------
# The coverage calls' fields (DESIGN_coverage_expansion.md B3; the author's ruling R3, 2026-10-28):
# the value-support check BY FIELD TYPE -- alias table for a term, every item for a list of terms,
# digit-exact for a number, the motion matcher for free text, no token check for a boolean.
# ---------------------------------------------------------------------------


def _term_supported(dotted: str, item: object, quote: str) -> bool:
    table, underspecified = COVERAGE_SUPPORT_TABLES[dotted]
    verbatim = getattr(item, "verbatim", None)
    if verbatim is None:
        return False
    resolved = getattr(item, "resolved", None)
    resolution = str(getattr(item, "resolution", "unrecognized"))
    if resolved == "other":
        # 2026-11-03 (the author's ruling): "other" carries the paper's phrase and is checked
        # against it; a bare "other" names nothing the quote could hold
        return str(verbatim).strip().lower() != "other" and phrase_in_quote(str(verbatim), quote)
    if resolution == "model_mapped":
        # schema 0.8.0 (C7): as in literal_value_supported, the paper's words and nothing else
        return phrase_in_quote(str(verbatim), quote)
    if resolved is not None and resolved in table:
        candidates = [str(resolved), *table[resolved]]
    elif resolved is not None:
        return True
    elif resolution == "underspecified":
        return _family_term_supported(str(verbatim), list(underspecified or []), quote)
    else:
        # D4 (2026-11-26, C12): a wording that C12 alone stops from resolving ("CONN toolbox
        # (SPM)": the alias table gave it SPM's member until the bare alias resolved only as
        # the whole wording) is supported as it was until then: by a name of that member in
        # the quote. C12 gives up the member of such a wording, and not the value. Read by its
        # own words alone, a value the checking pass supplies was refused whole wherever the
        # sentence words it otherwise (the review of D4's third build). Every other wording
        # the table leaves unresolved is read by its own words, as before D4: "FLIRT (SPM)" on
        # the coregistration method and "CAT12 (SPM12)" never resolved, and a quote that names
        # only SPM does not hold them (the review of the fourth build, which read every wording
        # that NAMES a member).
        return (
            phrase_in_quote(str(verbatim), quote)
            or stopped_wording_named(dotted, str(verbatim), quote) is not None
        )
    return any(phrase_in_quote(c, quote) for c in candidates)


def stopped_wording_named(dotted: str, words: str, quote: str) -> str | None:
    """D4 (2026-11-26, the author's ruling C12). For a wording that C12 alone stops from
    resolving (coverage_fields.member_the_alone_rule_stops): the member the alias gave it
    until then, where the quote holds a name of that member, its token or one of its aliases.
    None for every other wording, and where the quote holds no such name.

    The names are read by the quote's tokens (:func:`phrase_in_quote`), as the check of
    2026-10-26 and 2026-11-09 read the names of a term the table resolved: this is the
    reading such a wording had while the alias resolved it. One function for the two terms it
    supports: one that ends with no member (:func:`_term_supported`) and one that ends with
    that member from the model (extractor._process_answer). The fifth build read the second
    kind letter for letter and each quote on its own, so the same value was kept or refused
    by whether the model wrote the member (its review)."""
    member = member_the_alone_rule_stops(dotted, words)
    if member is None:
        return None
    names = [member, *COVERAGE_SUPPORT_TABLES[dotted][0].get(member, [])]
    return member if any(phrase_in_quote(name, quote) for name in names) else None


def unresolved_term_supported(dotted: str, term: object, quote: str) -> bool | None:
    """The check of 2026-10-26 and 2026-11-09 for ONE term that has no member, as
    :func:`step_value_supported` and :func:`coverage_value_supported` give it: None for a term
    that is no tool name (left to the checking pass) and for a field with no table, else
    whether its words stand in the quote as one run of tokens (for a family term, a term of
    its family; for a wording that C12 alone stops from resolving, also a name of the member
    the alias gave it: :func:`stopped_wording_named`). D4 asks it term by term, for an answer
    that has the member slot."""
    verbatim = str(getattr(term, "verbatim", "") or "")
    if not is_tool_name(verbatim):
        return None
    resolution = str(getattr(term, "resolution", "unrecognized"))
    if dotted in SUPPORT_TABLES:
        return literal_value_supported(dotted, verbatim, None, resolution, quote)
    if dotted in COVERAGE_SUPPORT_TABLES:
        return _term_supported(dotted, term, quote)
    return None


def _unjoined_tokens(s: str) -> tuple[list[str], list[bool], list[bool]]:
    """The tokens of ``s`` as :func:`tokens` reads them, with two joins of the normaliser undone:
    a token is cut again where the normaliser dropped the hyphen of a word that a line break
    split ("rigid-", line break, "body" is the token "rigidbody"), and where it dropped the
    space between a lone letter and a neighbour that holds a digit, on either side ("a 24" is
    the token "a24", "SPM12 a priori" holds the token "spm12a", "AFNI's 3dDespike" the token
    "s3ddespike"). Every other reading of the letters is the normaliser's own (case,
    ligatures, accents, the characters it maps).

    Returns the pieces and, for each, whether it is the second half and whether it is the
    first half of a word that a line break split. The cuts are found where two neighbouring
    characters of one token come from places of the text that stand apart by a run the
    normaliser's own rule dropped (span_resolver._hyphenation_drop_indices,
    _measurement_ws_drop_indices), so they are that rule's joins and no others."""
    lowered = s.lower()
    text, origin = normalize_with_offset_map(lowered)
    wrapped = _hyphenation_drop_indices(lowered)
    spaced = _measurement_ws_drop_indices(lowered)
    pieces: list[str] = []
    after: list[bool] = []
    before: list[bool] = []
    current, last, follows_wrap = "", -1, False
    for ch, place in zip(text, origin, strict=False):
        in_token = "a" <= ch <= "z" or "0" <= ch <= "9"
        wrap = cut = False
        if current and in_token:
            between = range(last + 1, place)
            wrap = any(k in wrapped for k in between)
            cut = wrap or any(k in spaced for k in between)
        if current and (cut or not in_token):
            pieces.append(current)
            after.append(follows_wrap)
            before.append(wrap)
            current, follows_wrap = "", wrap
        if in_token:
            current += ch
            last = place
    if current:
        pieces.append(current)
        after.append(follows_wrap)
        before.append(False)
    return pieces, after, before


def _pieces_stand(want: list[str], have: list[str], after: list[bool], before: list[bool]) -> bool:
    """Whether the pieces ``want`` stand in the pieces ``have`` as one run. A piece of ``want``
    is one piece of ``have``, or two or more that a line break split, put together again
    ("mixture" is "mix" and "ture"; "rigid-body" is "rigid" and "body" as they are). The run
    may not begin with the second half of a split word, nor end with the first half."""
    for start in range(len(have)):
        if after[start]:
            continue
        at = last = start
        for word in want:
            if at >= len(have):
                break
            piece = have[at]
            while len(piece) < len(word) and before[at] and at + 1 < len(have):
                at += 1
                piece += have[at]
            if piece != word:
                break
            last = at
            at += 1
        else:
            if not before[last]:
                return True
    return False


def words_stand_in(words: str, quote: str) -> bool:
    """Whether the words stand in the quote: as one run of the quote's tokens
    (:func:`phrase_in_quote`), or as one run of its tokens with two joins undone.

    The second reading is for two joins the quote's tokenizer makes and a faithful copy of the
    paper's words does not (the review of D4, 2026-11-26): a lone letter and a neighbour that
    holds a digit ("a 24-parameter model" is the tokens "a24", "parameter", "model") and a
    word that a line break split at a hyphen ("rigid-", line break, "body" is the token
    "rigidbody"). Both sides are read by :func:`_unjoined_tokens`: the tokenizer's own tokens,
    cut again at those two joins. The pieces of the words must stand in the pieces of the
    quote as one run (:func:`_pieces_stand`), each piece whole; no word form is tolerated
    there and no first-use variant is tried. A word that a line break split in the quote may
    be written either way in the words: with its hyphen ("rigid-body") or put together again
    ("mixture" for "mix-", line break, "ture"). The seventh build read it only the first way,
    and refused a faithful copy whose run also crossed the other join (its review).

    One edge is checked in the second reading: the run may not begin with the second half, or
    end with the first half, of a word that a line break split. "BET" does not stand in
    "opti-", line break, "BET", which the tokens read as the one word "optibet", nor "FLIRT"
    in "MC-", line break, "FLIRT" (the review of D4's third build, where this reading took the
    second half of such a word for a word of its own). Such a break may stand inside the run.
    The join of a lone letter to its neighbour is read across on purpose.

    The second to the sixth build read the quote a second time letter by letter, on the text
    repair's reading (synonym_resolver.repair_text), which is not the tokenizer's. From the
    third on, a combining mark ended a word there and not in the tokens (in the sixth build a
    capital whose lower case is two characters did too), so half a word could stand, and in
    each of them an accent written decomposed in the quote lost a faithful copy. The fourth
    and the fifth build found a line break by a pattern of their own: the fourth's missed a
    blank line, and both took a Unicode hyphen for the ASCII one (the reviews of those
    builds). The pieces are the tokenizer's now, so the two readings cannot disagree about a
    letter.

    The first reading keeps its own tolerances: a half of a split word that the tokens match
    by their rules stands, as before D4 ("SPM" in "SPM-", line break, "12")."""
    if phrase_in_quote(words, quote):
        return True
    want = _unjoined_tokens(words)[0]
    if not want:
        return False
    return _pieces_stand(want, *_unjoined_tokens(quote))


def _quotes(quotes: str | Sequence[str]) -> list[str]:
    return [quotes] if isinstance(quotes, str) else list(quotes)


def term_from_quote(
    dotted: str,
    term: object,
    quotes: str | Sequence[str],
    value_context: float | None = None,
) -> bool:
    """D4 (2026-11-26, the author's ruling C7): "a member returned with no term from the quote is
    refused". Whether a term that has a member came from its quote. A term with no member is
    not asked: there is nothing to refuse.

    ``quotes`` is the text of the value's quote, or of each of its quotes where the evidence is
    in two or three places. Each is read on its own: a term whose first word ends one quote and
    whose second word begins another stands in neither (the review of D4).

    The term is from the quote when its own words stand in one of them
    (:func:`words_stand_in`). The words are read whole: the first five builds cut them at an
    "@", as an alias with its ``@VALUE`` marker is. "@SSwarper" was checked as nothing, and
    from the third build on "AFNI @ANATICOR" was checked as "AFNI" (the review of the fifth).
    That is the whole check for a member the model read and the table did not confirm
    (``model_mapped``), and for ``other``, which names nothing a quote could
    hold: a bare "other" is no term (the word alone, whatever punctuation or underscore
    stands around it). One wording has a second support, asked by the caller: the one C12
    alone stops from resolving (:func:`stopped_wording_named`).

    A value that is not the paper's words (the member's token, the table's wording where the
    paper's differs: "fd_power" beside a sentence about framewise displacement) is kept, for a
    member the table resolved, where one quote holds a name of the member: its token or an
    alias. Two conditions on that quote. No block of the field keeps the member off it: the
    sentence then names something the member is not ("MNI152 2009c symmetric" for the
    asymmetric template; C22). And an alias the table ties to a number (``phrase@VALUE``) counts
    only where that number is the sibling value (``value_context``) or stands in that quote in
    digits: "grand mean" in a sentence that says 100 is no name of the 10000 convention.

    A block is not read against the quote where the words themselves stand in it. The second
    build of D4 did that, to catch a value cut out of a blocked form ("rigid" out of "non-rigid
    registration"). Its review showed that a block written for a term fires on a whole sentence
    for other reasons ("ordinary least squares", "24 participants" and "expanded" each took
    6param off "six motion parameters"), and of the three stored values whose sentence a block
    of their member reads, two are such cases. A value cut out of a blocked form keeps the
    member the table gives its words, as before D4.

    A lexical test. A name of the member that is also a common word ("a" for the anatomical
    CompCor, "before", "linear", "first"), a short token that begins a longer identifier ("t"
    in "T1", "fsaverage" in "fsaverage5": the rule of 2026-10-26 for a number glued to a word),
    or the word "none" standing in the quote for another reason, passes it; the checking pass
    reads the sentence.

    Extraction only: a term the knowledge base filled has no words and is never passed here."""
    resolved = getattr(term, "resolved", None)
    if resolved is None:
        return True
    texts = _quotes(quotes)
    words = str(getattr(term, "verbatim", "") or "")
    if str(resolved) == "other" and re.sub(r"[\W_]+", "", words).lower() == "other":
        return False
    if any(words_stand_in(words, quote) for quote in texts):
        return True
    if str(resolved) == "other" or getattr(term, "resolution", None) == "model_mapped":
        return False
    tables = SUPPORT_TABLES.get(dotted) or COVERAGE_SUPPORT_TABLES.get(dotted)
    names = [str(resolved), *(tables[0].get(str(resolved), []) if tables else [])]

    def named_in(quote: str) -> bool:
        for name in names:
            gate = _alias_gate(name)
            if gate is not None and value_context != gate and gate not in numbers_stated(quote):
                continue
            if words_stand_in(_alias_text(name), quote):
                return True
        return False

    return any(
        named_in(quote) and not block_refuses(dotted, str(resolved), quote) for quote in texts
    )


def free_text_supported(value: str, quote: str) -> bool:
    """The motion matcher (motion_guard.quote_supports_value_inflected), restated here so the
    coverage check does not import the motion module: the value's tokens occur in the quote as one
    contiguous run, word form tolerated for alphabetic tokens, digits exact; a ``Name (ACRONYM)``
    first-use value is accepted through any of its variants."""
    q = tokens(quote)
    if not q:
        return False
    for variant in _first_use_variants(value):
        v = tokens(variant)
        if not v or len(v) > len(q):
            continue
        if any(
            all(token_equivalent(v[j], q[i + j]) for j in range(len(v)))
            for i in range(len(q) - len(v) + 1)
        ):
            return True
    return False


def coverage_value_supported(dotted: str, value: object, quote: str) -> bool | None:
    """The check ``_process_field`` applies to an EXTRACTED coverage-call field.

    ``None`` for a boolean (nothing to find) or a field this module does not know; ``True`` when
    supported; ``False`` when the value must be demoted to :data:`VALUE_UNSUPPORTED`.
    """
    if dotted in COVERAGE_BOOL_FIELDS:
        # 2026-11-09 (the author's item 2): a boolean is judged by the checking pass only; the
        # performed-phrase test (performed_phrase_supported) no longer demotes it
        return None
    if dotted in COVERAGE_BAND_FIELDS:
        band = value if isinstance(value, (tuple, list)) else ()
        edges = [e for e in band if e is not None]
        return bool(edges) and all(number_in_quote(float(e), quote) for e in edges)
    if dotted in COVERAGE_NUMERIC_FIELDS:
        try:
            return number_in_quote(float(value), quote)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return False
    if dotted in COVERAGE_NUMBER_LIST_FIELDS:
        # schema 0.8.0 (the scrub thresholds): every number of the list digit-exact in the quote.
        # A record written before 0.8.0 and read without migration holds the one number.
        numbers: list[Any] = list(value) if isinstance(value, (list, tuple)) else [value]
        try:
            return bool(numbers) and all(number_in_quote(float(n), quote) for n in numbers)
        except (TypeError, ValueError):
            return False
    if dotted == "temporal_filtering.cutoff":
        # 2026-12-24 (the author: "Fix the cutoffs"): the paper's words, and each number of them in
        # the quote, as for a band; words with no digit ("three cycles per scan") are judged by the
        # checking pass, as any text is
        stated = list(read_numbers(str(value or "")))
        return all(number_in_quote(n, quote) for n in stated) if stated else None
    # 2026-11-09 (the author's item 2): text, list and term fields are matched literally only for
    # the items that are tool names (is_tool_name); a field with no tool-name item is judged by the
    # checking pass only (None).
    if dotted in COVERAGE_TEXT_FIELDS:
        if value is None:
            return False
        return free_text_supported(str(value), quote) if is_tool_name(str(value)) else None
    if dotted in COVERAGE_LIST_FIELDS:
        items = list(value) if isinstance(value, (list, tuple)) else []
        if not items:
            return False
        tools = [it for it in items if is_tool_name(str(getattr(it, "verbatim", it) or ""))]
        return all(_term_supported(dotted, it, quote) for it in tools) if tools else None
    if dotted in COVERAGE_SUPPORT_TABLES:
        if not is_tool_name(str(getattr(value, "verbatim", value) or "")):
            return None
        return _term_supported(dotted, value, quote)
    return None


#: 2026-11-02, the author's queued fix: "an operation word is not a convention value". The words that
#: name the OPERATION of intensity normalisation (and the words around them) state no convention.
#: A returned convention made only of these -- Gracia-Tabuenca's "normalization", the prompt's own
#: "intensity normalized" example -- is not a value. Word forms tolerated (token_equivalent).
_CONVENTION_OPERATION_WORDS: tuple[str, ...] = (
    "normalization",
    "normalisation",
    "scaling",
    "intensity",
    "signal",
    "global",
    "data",
    "the",
    "of",
    "was",
    "were",
    "applied",
)


def is_operation_word_only(dotted: str, verbatim: str) -> bool:
    """True when a ``intensity_normalization.convention`` value names only the operation: every token
    is an operation word (word forms tolerated), so no convention -- no "grand mean", "median", "mode",
    target number -- is stated. Any other field: False."""
    if dotted != "intensity_normalization.convention":
        return False
    toks = tokens(verbatim)
    return bool(toks) and all(
        any(token_equivalent(t, w) for w in _CONVENTION_OPERATION_WORDS) for t in toks
    )


def performed_phrase_supported(kind: str, quote: str) -> bool:
    """R3 as amended by the author's item 2 (2026-10-28): a ``performed`` quote supports the boolean
    only when it contains one of its step's FROZEN phrases (coverage_fields.PERFORMED_PHRASES), taken
    whole, token-run matched with word forms tolerated. A quote about a different step -- chen's
    slice-timing ``performed`` quoting the de-spiking sentence -- fails and renders unverifiable."""
    return any(phrase_in_quote(phrase, quote) for phrase in PERFORMED_PHRASES.get(kind, ()))


def version_in_quote(version: str, quote: str) -> bool:
    """report v2 §1c (2026-10-29): a software version is supported when it occurs in the quote as a
    whole version string, digit-exact, optionally written with a "v"/"version" prefix ("5.3" in
    "FreeSurfer v5.3"; not in "15.3" or "5.30"). The token matcher cannot do this: "v5.3" tokenises
    as "v5" and "3"."""
    v = version.strip().lstrip("vV").strip()
    if not v:
        return False
    pattern = r"(?<![0-9A-Za-z.])(?:v|version\s*)?" + re.escape(v) + r"(?![0-9])(?!\.[0-9])"
    return re.search(pattern, quote, re.IGNORECASE) is not None


def locate_phrase(phrase: str, text: str) -> tuple[int, int] | None:
    """Where ``phrase`` first occurs in ``text`` (2026-11-11, Stage 2b item 3: an ``applies_to`` is
    looked for in the whole methods text, headings included, when its value's sentence does not
    carry it). The words in order, case-insensitive, a plural "s"/"es" tolerated on an alphabetic
    word, any run of non-word characters between words (dashes, spaces, line breaks), whole words
    only; a ``Name (ACRONYM)`` phrase is also looked for through each of its first-use variants."""
    best: tuple[int, int] | None = None
    for variant in _first_use_variants(phrase):
        words = re.findall(r"[A-Za-z0-9]+", variant)
        if not words:
            continue
        parts = [re.escape(w) + ("(?:e?s)?" if w.isalpha() else "") for w in words]
        rx = re.compile(r"(?<![A-Za-z0-9])" + r"[\W_]+".join(parts) + r"(?![A-Za-z0-9])", re.I)
        m = rx.search(text)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), m.end())
    return best
