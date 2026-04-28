"""
Arithmetic expression grammar (LR parsing).

This module is kept for backwards compatibility with the original fixed-grammar
implementation. Newer code should prefer `grammar_spec.py` and pass an explicit
`GrammarSpec` to the algorithms.
"""

from __future__ import annotations

from typing import List, Tuple

from grammar_spec import arithmetic_grammar

_G = arithmetic_grammar()

# Production index 0 is augmented start (as before)
PRODUCTIONS: List[Tuple[str, List[str]]] = [(lhs, list(rhs)) for lhs, rhs in _G.productions]

START: str = _G.start
END_MARKER: str = _G.end_marker

NONTERMINALS = _G.nonterminals
TERMINALS = _G.terminals

ALL_SYMBOLS = _G.all_symbols


def rhs_str(prod_idx: int) -> str:
    lhs, rhs = PRODUCTIONS[prod_idx]
    return f"{lhs} -> {' '.join(rhs)}"
