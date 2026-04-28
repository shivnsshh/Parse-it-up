"""Compute FIRST and FOLLOW sets (defaulting to arithmetic grammar)."""

from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional, Set

from grammar_spec import GrammarSpec, arithmetic_grammar


def first_sets(grammar: Optional[GrammarSpec] = None) -> Dict[str, Set[str]]:
    g = grammar or arithmetic_grammar()
    first: Dict[str, Set[str]] = {x: set() for x in g.nonterminals | g.terminals}
    for t in g.terminals:
        first[t].add(t)

    changed = True
    while changed:
        changed = False
        for lhs, rhs in g.productions:
            if not rhs:
                continue
            # FIRST(rhs) contributes to FIRST(lhs)
            sym0 = rhs[0]
            before = len(first[lhs])
            first[lhs] |= first[sym0]
            if len(first[lhs]) > before:
                changed = True
    return first


def _first_of_beta(beta: List[str], first: Dict[str, Set[str]]) -> Set[str]:
    if not beta:
        return set()
    return set(first[beta[0]])


def follow_sets(
    first: Dict[str, Set[str]], grammar: Optional[GrammarSpec] = None
) -> Dict[str, Set[str]]:
    g = grammar or arithmetic_grammar()
    follow: Dict[str, Set[str]] = {x: set() for x in g.nonterminals}
    follow[g.start].add(g.end_marker)

    changed = True
    while changed:
        changed = False
        for lhs, rhs in g.productions:
            for i, sym in enumerate(rhs):
                if sym not in g.nonterminals:
                    continue
                beta = rhs[i + 1 :]
                if beta:
                    trailer = _first_of_beta(beta, first)
                else:
                    trailer = follow[lhs].copy()
                before = len(follow[sym])
                follow[sym] |= trailer
                if len(follow[sym]) > before:
                    changed = True
    return follow


def first_of_string(
    syms: List[str], first: Dict[str, Set[str]], grammar: Optional[GrammarSpec] = None
) -> FrozenSet[str]:
    g = grammar or arithmetic_grammar()
    if not syms:
        return frozenset({g.end_marker})
    return frozenset(first[syms[0]])


def serialize_sets(d: Dict[str, Set[str]]) -> Dict[str, List[str]]:
    return {k: sorted(v) for k, v in sorted(d.items())}
