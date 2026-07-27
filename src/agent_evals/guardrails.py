"""Deterministic guardrails: zero LLM call, same input, same output.

The citation guardrail answers one narrow question: does the answer *anchor*
itself in the retrieved context? An answer is anchored when it either

* cites at least one passage marker that exists in the context (``[P1]``,
  ``[P1][P3]`` or ``[P1, P3]``), or
* quotes, between double quotes, a span of at least ``min_quote_words`` words
  that appears verbatim (case and whitespace insensitive) in the context.

A marker pointing to a passage that does not exist (``[P7]`` when only P1-P2
were retrieved) is a fabricated citation: the guardrail fails the answer even if
other markers are valid.

It does **not** say whether the answer is faithful: a fabricated claim can sit
behind a perfectly valid ``[P2]``. That is the judge's job. The guardrail is
cheap, auditable, and catches the "answer from nowhere" failure mode before any
LLM call is spent.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_MARKER_GROUP = re.compile(r"\[(P\d+(?:\s*,\s*P\d+)*)\]")
_PASSAGE_LINE = re.compile(r"^\[(P\d+)\]\s?(.*)$", re.MULTILINE)
_QUOTE = re.compile(r"[\"“]([^\"”]+)[\"”]")
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class CitationCheck:
    """Outcome of the citation guardrail, with the evidence behind it."""

    passed: bool
    markers: tuple[str, ...]
    quotes: tuple[str, ...]
    reason: str
    unknown_markers: tuple[str, ...] = ()


def _normalise(text: str) -> str:
    return _SPACES.sub(" ", text).strip().lower()


def parse_passages(context: str) -> dict[str, str]:
    """Map passage ids to their text from a ``[Pn] text`` formatted context."""
    return {m.group(1): m.group(2) for m in _PASSAGE_LINE.finditer(context)}


def find_markers(answer: str) -> tuple[str, ...]:
    """Passage markers cited in the answer, in order of first appearance."""
    seen: dict[str, None] = {}
    for group in _MARKER_GROUP.findall(answer):
        for marker in re.split(r"\s*,\s*", group):
            seen.setdefault(marker, None)
    return tuple(seen)


def find_anchoring_quotes(answer: str, context: str, min_quote_words: int = 4) -> tuple[str, ...]:
    """Quoted spans of the answer that appear verbatim in the context."""
    haystack = _normalise(" ".join(parse_passages(context).values()) or context)
    return tuple(
        q
        for q in _QUOTE.findall(answer)
        if len(q.split()) >= min_quote_words and _normalise(q) in haystack
    )


def check_citations(answer: str, context: str, min_quote_words: int = 4) -> CitationCheck:
    """Run the citation guardrail and return the decision with its evidence."""
    known = parse_passages(context)
    cited = find_markers(answer)
    markers = tuple(m for m in cited if m in known)
    unknown = tuple(m for m in cited if m not in known)
    quotes = find_anchoring_quotes(answer, context, min_quote_words)

    if unknown:
        reason = f"cites passage(s) absent from the context: {', '.join(unknown)}"
        return CitationCheck(False, markers, quotes, reason, unknown)

    if markers or quotes:
        evidence = [f"cites {', '.join(markers)}"] if markers else []
        evidence += [f"quotes {len(quotes)} verbatim span(s)"] if quotes else []
        return CitationCheck(True, markers, quotes, "; ".join(evidence))
    return CitationCheck(False, (), (), "no passage marker and no verbatim quote from the context")


def guardrail_has_citation(answer: str, context: str) -> bool:
    """True if the answer anchors at least one span of the context. Deterministic, 0 LLM call."""
    return check_citations(answer, context).passed
