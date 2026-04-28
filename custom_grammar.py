"""
Parse and validate a constrained BNF grammar entered by users.

Constraints (to keep scope manageable):
- Nonterminals: uppercase identifiers (optionally containing digits/underscores and a trailing ')
- Terminals: lowercase identifiers (digits/underscores allowed) OR single-quoted literals like '+' or '('
- No epsilon productions (no empty RHS alternatives)
- Limits: <= 10 nonterminals, <= 20 productions (excluding the augmented start production)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple

from grammar_spec import GrammarSpec, Production, make_grammar


_RE_NONTERM = re.compile(r"^[A-Z][A-Z0-9_]*'?$")
_RE_TERM_WORD = re.compile(r"^[a-z][a-z0-9_]*$")
_RE_QUOTED = re.compile(r"^'([^'\s]+)'$")  # no spaces; simplest teaching-friendly form


@dataclass(frozen=True)
class GrammarLimits:
    max_nonterminals: int = 10
    max_productions: int = 20


def _tokenize_rhs(rhs: str) -> List[str]:
    # Split by whitespace; quoted literals stay intact because they cannot contain spaces.
    parts = [p for p in rhs.strip().split() if p]
    syms: List[str] = []
    for p in parts:
        m = _RE_QUOTED.match(p)
        if m:
            syms.append(m.group(1))
        else:
            syms.append(p)
    return syms


def _parse_line(line: str) -> Tuple[str, List[List[str]]]:
    # Strip comments.
    line = line.split("#", 1)[0].strip()
    if not line:
        raise ValueError("Empty line")
    if "->" not in line:
        raise ValueError("Missing '->' in production.")
    lhs_raw, rhs_raw = [x.strip() for x in line.split("->", 1)]
    lhs = lhs_raw
    if not _RE_NONTERM.match(lhs):
        raise ValueError(
            f"Invalid LHS nonterminal {lhs!r}. Use uppercase like E or STMT."
        )
    alts = [a.strip() for a in rhs_raw.split("|")]
    if any(a == "" for a in alts):
        raise ValueError("Epsilon (empty) alternatives are not supported.")
    rhs_alts: List[List[str]] = []
    for a in alts:
        syms = _tokenize_rhs(a)
        if not syms:
            raise ValueError("Epsilon (empty) alternatives are not supported.")
        rhs_alts.append(syms)
    return lhs, rhs_alts


def parse_bnf(
    grammar_bnf: str,
    *,
    start_symbol: str,
    limits: Optional[GrammarLimits] = None,
    end_marker: str = "$",
) -> GrammarSpec:
    lim = limits or GrammarLimits()
    start_symbol = start_symbol.strip()
    if not _RE_NONTERM.match(start_symbol):
        raise ValueError(
            f"Invalid start symbol {start_symbol!r}. Must be an uppercase nonterminal."
        )

    raw_lines = [ln for ln in grammar_bnf.splitlines()]
    parsed: List[Tuple[str, List[List[str]]]] = []
    for i, ln in enumerate(raw_lines, start=1):
        stripped = ln.split("#", 1)[0].strip()
        if not stripped:
            continue
        try:
            parsed.append(_parse_line(stripped))
        except ValueError as e:
            raise ValueError(f"Line {i}: {e}") from e

    if not parsed:
        raise ValueError("Grammar is empty.")

    nonterms = {lhs for lhs, _ in parsed}
    if start_symbol not in nonterms:
        raise ValueError(
            f"Start symbol {start_symbol!r} must appear as a production LHS."
        )
    if len(nonterms) > lim.max_nonterminals:
        raise ValueError(
            f"Too many nonterminals ({len(nonterms)}). Limit is {lim.max_nonterminals}."
        )

    # Flatten into productions (one per alternative).
    prods: List[Production] = []
    for lhs, alts in parsed:
        for rhs in alts:
            prods.append((lhs, list(rhs)))

    if len(prods) > lim.max_productions:
        raise ValueError(
            f"Too many productions ({len(prods)}). Limit is {lim.max_productions}."
        )

    # Validate RHS symbols: nonterminals must exist; terminals must match constraints.
    rhs_symbols = {s for _, rhs in prods for s in rhs}
    for s in sorted(rhs_symbols):
        if _RE_NONTERM.match(s):
            if s not in nonterms:
                raise ValueError(f"Nonterminal {s!r} is used but never defined as an LHS.")
            continue
        if _RE_TERM_WORD.match(s):
            continue
        # punctuation/literal terminals will already be unquoted by _tokenize_rhs
        if s and not any(ch.isspace() for ch in s):
            continue
        raise ValueError(
            f"Invalid symbol {s!r}. Use uppercase nonterminals, lowercase terminals, or quoted literals like '+'."
        )

    # Augment the grammar with a unique start.
    aug = "S'"
    while aug in nonterms:
        aug = aug + "'"
        if len(aug) > 10:
            aug = "S0"
            break
    while aug in nonterms:
        aug = aug + "_"

    augmented: List[Production] = [(aug, [start_symbol])] + prods
    # Let make_grammar infer terminals; force nonterminals to include augmented.
    full_nonterms = frozenset(set(nonterms) | {aug})
    g = make_grammar(augmented, start=aug, end_marker=end_marker, nonterminals=full_nonterms)
    return g

