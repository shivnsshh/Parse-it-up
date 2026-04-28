"""
LR(0) / LR(1) state construction, SLR and LALR parse tables.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from first_follow import first_sets, follow_sets
from grammar_spec import GrammarSpec, arithmetic_grammar

# LR(0) item: production index + dot position
LR0Item = Tuple[int, int]
# LR(1) item: production index + dot + lookahead terminal
LR1Item = Tuple[int, int, str]


def _rhs(g: GrammarSpec, prod_idx: int) -> List[str]:
    return g.productions[prod_idx][1]


def _lhs(g: GrammarSpec, prod_idx: int) -> str:
    return g.productions[prod_idx][0]


def closure_lr0(g: GrammarSpec, items: FrozenSet[LR0Item]) -> FrozenSet[LR0Item]:
    J = set(items)
    changed = True
    while changed:
        changed = False
        for prod_idx, dot in list(J):
            rhs = _rhs(g, prod_idx)
            if dot >= len(rhs):
                continue
            B = rhs[dot]
            if B not in g.nonterminals:
                continue
            for p, (lhs, _) in enumerate(g.productions):
                if lhs == B:
                    t = (p, 0)
                    if t not in J:
                        J.add(t)
                        changed = True
    return frozenset(J)


def goto_lr0(g: GrammarSpec, items: FrozenSet[LR0Item], x: str) -> FrozenSet[LR0Item]:
    J: Set[LR0Item] = set()
    for prod_idx, dot in items:
        rhs = _rhs(g, prod_idx)
        if dot < len(rhs) and rhs[dot] == x:
            J.add((prod_idx, dot + 1))
    return closure_lr0(g, frozenset(J)) if J else frozenset()


def _first_beta_a(
    beta: List[str], a: str, first: Dict[str, Set[str]]
) -> Set[str]:
    if not beta:
        return {a}
    return set(first[beta[0]])


def closure_lr1(
    g: GrammarSpec, items: FrozenSet[LR1Item], first: Dict[str, Set[str]]
) -> FrozenSet[LR1Item]:
    J = set(items)
    changed = True
    while changed:
        changed = False
        for prod_idx, dot, la in list(J):
            rhs = _rhs(g, prod_idx)
            if dot >= len(rhs):
                continue
            B = rhs[dot]
            if B not in g.nonterminals:
                continue
            beta = rhs[dot + 1 :]
            for p, (lhs, _) in enumerate(g.productions):
                if lhs != B:
                    continue
                for b in _first_beta_a(beta, la, first):
                    t = (p, 0, b)
                    if t not in J:
                        J.add(t)
                        changed = True
    return frozenset(J)


def goto_lr1(
    g: GrammarSpec, items: FrozenSet[LR1Item], x: str, first: Dict[str, Set[str]]
) -> FrozenSet[LR1Item]:
    J: Set[LR1Item] = set()
    for prod_idx, dot, la in items:
        rhs = _rhs(g, prod_idx)
        if dot < len(rhs) and rhs[dot] == x:
            J.add((prod_idx, dot + 1, la))
    return closure_lr1(g, frozenset(J), first) if J else frozenset()


def _collect_lr0_states(g: GrammarSpec) -> List[FrozenSet[LR0Item]]:
    i0 = closure_lr0(g, frozenset({(0, 0)}))
    states: List[FrozenSet[LR0Item]] = [i0]
    index: Dict[FrozenSet[LR0Item], int] = {i0: 0}
    queue = [i0]
    symbols = sorted(
        (g.nonterminals | g.terminals) - {g.end_marker},
        key=lambda s: (s not in g.nonterminals, s),
    )
    while queue:
        I = queue.pop(0)
        idx = index[I]
        for x in symbols:
            nxt = goto_lr0(g, I, x)
            if not nxt:
                continue
            if nxt not in index:
                index[nxt] = len(states)
                states.append(nxt)
                queue.append(nxt)
    return states


def _collect_lr1_states(
    g: GrammarSpec, first: Dict[str, Set[str]]
) -> List[FrozenSet[LR1Item]]:
    i0 = closure_lr1(g, frozenset({(0, 0, g.end_marker)}), first)
    states: List[FrozenSet[LR1Item]] = [i0]
    index: Dict[FrozenSet[LR1Item], int] = {i0: 0}
    queue = [i0]
    symbols = sorted(
        (g.nonterminals | g.terminals) - {g.end_marker},
        key=lambda s: (s not in g.nonterminals, s),
    )
    while queue:
        I = queue.pop(0)
        for x in symbols:
            nxt = goto_lr1(g, I, x, first)
            if not nxt:
                continue
            if nxt not in index:
                index[nxt] = len(states)
                states.append(nxt)
                queue.append(nxt)
    return states


def _lr0_core_from_lr1(items: FrozenSet[LR1Item]) -> FrozenSet[LR0Item]:
    return frozenset((p, d) for p, d, _ in items)


def _lr1_goto_index(
    g: GrammarSpec, lr1_states: List[FrozenSet[LR1Item]], first: Dict[str, Set[str]]
) -> Dict[Tuple[int, str], int]:
    index = {st: i for i, st in enumerate(lr1_states)}
    symbols = sorted(
        (g.nonterminals | g.terminals) - {g.end_marker},
        key=lambda s: (s not in g.nonterminals, s),
    )
    out: Dict[Tuple[int, str], int] = {}
    for i, I in enumerate(lr1_states):
        for x in symbols:
            nxt = goto_lr1(g, I, x, first)
            if nxt and nxt in index:
                out[(i, x)] = index[nxt]
    return out


def _lalr_from_lr1(
    g: GrammarSpec,
    lr1_states: List[FrozenSet[LR1Item]],
    lr1_goto: Dict[Tuple[int, str], int],
) -> Tuple[List[FrozenSet[LR1Item]], Dict[Tuple[int, str], int]]:
    """Merge LR(1) states with identical LR(0) core; remap transitions."""
    n = len(lr1_states)
    core_of = [_lr0_core_from_lr1(st) for st in lr1_states]
    core_to_rep: Dict[FrozenSet[LR0Item], int] = {}
    group_members: List[List[int]] = []
    merged_id = [0] * n
    for i, c in enumerate(core_of):
        if c not in core_to_rep:
            core_to_rep[c] = len(group_members)
            group_members.append([])
        gid = core_to_rep[c]
        group_members[gid].append(i)
        merged_id[i] = gid

    merged_states: List[FrozenSet[LR1Item]] = []
    for idxs in group_members:
        u: Set[LR1Item] = set()
        for i in idxs:
            u |= set(lr1_states[i])
        merged_states.append(frozenset(u))

    symbols = sorted(
        (g.nonterminals | g.terminals) - {g.end_marker},
        key=lambda s: (s not in g.nonterminals, s),
    )
    merged_trans: Dict[Tuple[int, str], int] = {}
    for ga, idxs in enumerate(group_members):
        rep = idxs[0]
        for x in symbols:
            key = (rep, x)
            if key not in lr1_goto:
                continue
            j = lr1_goto[key]
            merged_trans[(ga, x)] = merged_id[j]

    return merged_states, merged_trans


@dataclass
class TableConflict:
    kind: str  # shift_reduce | reduce_reduce
    state: int
    symbol: str
    actions: List[str]


@dataclass
class ParseTables:
    kind: str  # slr | lalr
    states: List[dict]  # serialized items for UI
    action: Dict[Tuple[int, str], List[str]]
    goto: Dict[Tuple[int, str], int]
    conflicts: List[TableConflict] = field(default_factory=list)


def _serialize_lr0_state(g: GrammarSpec, st: FrozenSet[LR0Item]) -> List[str]:
    lines = []
    for prod_idx, dot in sorted(st):
        lhs, rhs = g.productions[prod_idx]
        before = rhs[:dot]
        after = rhs[dot:]
        rhs_str = " ".join(before) + " · " + " ".join(after) if after else " ".join(before) + " ·"
        lines.append(f"{lhs} -> {rhs_str}")
    return lines


def _serialize_lr1_state(g: GrammarSpec, st: FrozenSet[LR1Item]) -> List[str]:
    lines = []
    for prod_idx, dot, la in sorted(st):
        lhs, rhs = g.productions[prod_idx]
        before = rhs[:dot]
        after = rhs[dot:]
        rhs_str = " ".join(before) + " · " + " ".join(after) if after else " ".join(before) + " ·"
        lines.append(f"[{la}] {lhs} -> {rhs_str}")
    return lines


def _build_slr_table_from_lr0(
    g: GrammarSpec,
    states: List[FrozenSet[LR0Item]],
    follow: Dict[str, Set[str]],
) -> ParseTables:
    action: Dict[Tuple[int, str], List[str]] = {}
    goto: Dict[Tuple[int, str], int] = {}
    conflicts: List[TableConflict] = []

    def add_action(s: int, sym: str, act: str) -> None:
        key = (s, sym)
        action.setdefault(key, [])
        if act not in action[key]:
            action[key].append(act)

    symbols = sorted(
        (g.nonterminals | g.terminals) - {g.end_marker},
        key=lambda s: (s not in g.nonterminals, s),
    )

    for i, I in enumerate(states):
        for x in symbols:
            nxt = goto_lr0(g, I, x)
            if not nxt:
                continue
            j = states.index(nxt)
            if x in g.nonterminals:
                goto[(i, x)] = j
            else:
                add_action(i, x, f"s{j}")

        for prod_idx, dot in I:
            rhs = _rhs(g, prod_idx)
            if dot != len(rhs):
                continue
            lhs = _lhs(g, prod_idx)
            if lhs == g.start and prod_idx == 0:
                add_action(i, g.end_marker, "acc")
            else:
                for a in follow[lhs]:
                    add_action(i, a, f"r{prod_idx}")

    for (s, sym), acts in list(action.items()):
        if len(acts) <= 1:
            continue
        reduces = [a for a in acts if a.startswith("r")]
        shifts = [a for a in acts if a.startswith("s")]
        if shifts and reduces:
            conflicts.append(
                TableConflict("shift_reduce", s, sym, acts.copy())
            )
        elif len(reduces) > 1:
            conflicts.append(
                TableConflict("reduce_reduce", s, sym, acts.copy())
            )

    ser_states = [
        {"id": i, "items": _serialize_lr0_state(g, I)} for i, I in enumerate(states)
    ]
    return ParseTables(
        kind="slr",
        states=ser_states,
        action=action,
        goto=goto,
        conflicts=conflicts,
    )


def _build_lalr_table_merged(
    g: GrammarSpec,
    merged_states: List[FrozenSet[LR1Item]],
    merged_trans: Dict[Tuple[int, str], int],
) -> ParseTables:
    action: Dict[Tuple[int, str], List[str]] = {}
    goto: Dict[Tuple[int, str], int] = {}
    conflicts: List[TableConflict] = []

    def add_action(s: int, sym: str, act: str) -> None:
        key = (s, sym)
        action.setdefault(key, [])
        if act not in action[key]:
            action[key].append(act)

    symbols = sorted(
        (g.nonterminals | g.terminals) - {g.end_marker},
        key=lambda s: (s not in g.nonterminals, s),
    )

    for i, I in enumerate(merged_states):
        for x in symbols:
            key = (i, x)
            if key not in merged_trans:
                continue
            j = merged_trans[key]
            if x in g.nonterminals:
                goto[(i, x)] = j
            else:
                add_action(i, x, f"s{j}")

        for prod_idx, dot, la in I:
            rhs = _rhs(g, prod_idx)
            if dot != len(rhs):
                continue
            lhs = _lhs(g, prod_idx)
            if lhs == g.start and prod_idx == 0:
                add_action(i, la, "acc")
            else:
                add_action(i, la, f"r{prod_idx}")

    for (s, sym), acts in list(action.items()):
        if len(acts) <= 1:
            continue
        reduces = [a for a in acts if a.startswith("r")]
        shifts = [a for a in acts if a.startswith("s")]
        if shifts and reduces:
            conflicts.append(
                TableConflict("shift_reduce", s, sym, acts.copy())
            )
        elif len(reduces) > 1:
            conflicts.append(
                TableConflict("reduce_reduce", s, sym, acts.copy())
            )

    ser_states = [
        {"id": i, "items": _serialize_lr1_state(g, I)} for i, I in enumerate(merged_states)
    ]
    return ParseTables(
        kind="lalr",
        states=ser_states,
        action=action,
        goto=goto,
        conflicts=conflicts,
    )


def build_slr_table(grammar: Optional[GrammarSpec] = None) -> ParseTables:
    g = grammar or arithmetic_grammar()
    first = first_sets(g)
    follow = follow_sets(first, g)
    states = _collect_lr0_states(g)
    return _build_slr_table_from_lr0(g, states, follow)


def build_lalr_table(grammar: Optional[GrammarSpec] = None) -> ParseTables:
    g = grammar or arithmetic_grammar()
    first = first_sets(g)
    lr1 = _collect_lr1_states(g, first)
    lr1_goto = _lr1_goto_index(g, lr1, first)
    merged_states, merged_trans = _lalr_from_lr1(g, lr1, lr1_goto)
    return _build_lalr_table_merged(g, merged_states, merged_trans)


def _state_graph_edges_lr0(g: GrammarSpec, states: List[FrozenSet[LR0Item]]) -> List[dict]:
    edges: List[dict] = []
    symbols = sorted(
        (g.nonterminals | g.terminals) - {g.end_marker},
        key=lambda s: (s not in g.nonterminals, s),
    )
    for i, I in enumerate(states):
        for x in symbols:
            nxt = goto_lr0(g, I, x)
            if not nxt:
                continue
            j = states.index(nxt)
            edges.append({"from": i, "to": j, "symbol": x})
    return edges


def build_state_graph(
    kind: str, grammar: Optional[GrammarSpec] = None
) -> Tuple[List[dict], List[dict]]:
    g = grammar or arithmetic_grammar()
    first = first_sets(g)
    if kind == "slr":
        st = _collect_lr0_states(g)
        edges = _state_graph_edges_lr0(g, st)
        nodes = [{"id": i, "label": f"I{i}"} for i in range(len(st))]
        return nodes, edges
    lr1 = _collect_lr1_states(g, first)
    lr1_goto = _lr1_goto_index(g, lr1, first)
    merged_states, merged_trans = _lalr_from_lr1(g, lr1, lr1_goto)
    edges = [
        {"from": i, "to": j, "symbol": x}
        for (i, x), j in sorted(merged_trans.items())
    ]
    nodes = [{"id": i, "label": f"I{i}"} for i in range(len(merged_states))]
    return nodes, edges
