"""ParseItUp API — bottom-up parsing workbench."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from custom_grammar import GrammarLimits, parse_bnf
from first_follow import first_sets, follow_sets, serialize_sets
from grammar_spec import GrammarSpec, arithmetic_grammar, rhs_str as rhs_str_g
from lexer import format_token_stream, tokenize, tokenize_generic
from lr_tables import build_lalr_table, build_slr_table, build_state_graph
from parse_trace import ast_to_dict, evaluate_ast, parse_with_trace

app = FastAPI(title="ParseItUp", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _serialize_table(t) -> Dict[str, Any]:
    action: Dict[str, List[str]] = {}
    for (s, sym), acts in sorted(t.action.items()):
        action[f"{s},{sym}"] = acts
    goto: Dict[str, int] = {}
    for (s, sym), j in sorted(t.goto.items()):
        goto[f"{s},{sym}"] = j
    return {
        "kind": t.kind,
        "states": t.states,
        "action": action,
        "goto": goto,
        "conflicts": [
            {
                "kind": c.kind,
                "state": c.state,
                "symbol": c.symbol,
                "actions": c.actions,
            }
            for c in t.conflicts
        ],
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/grammar")
def grammar_info() -> dict:
    g = arithmetic_grammar()
    first = first_sets(g)
    follow = follow_sets(first, g)
    return {
        "productions": [
            {"id": i, "lhs": lhs, "rhs": rhs, "text": rhs_str_g(g, i)}
            for i, (lhs, rhs) in enumerate(g.productions)
        ],
        "first": serialize_sets(first),
        "follow": serialize_sets(follow),
    }


@app.get("/tables/{kind}")
def tables(kind: str) -> dict:
    if kind == "slr":
        return _serialize_table(build_slr_table())
    if kind == "lalr":
        return _serialize_table(build_lalr_table())
    raise HTTPException(status_code=400, detail="kind must be slr or lalr")


@app.get("/graph/{kind}")
def graph(kind: str) -> dict:
    if kind not in ("slr", "lalr"):
        raise HTTPException(status_code=400, detail="kind must be slr or lalr")
    nodes, edges = build_state_graph(kind)
    return {"nodes": nodes, "edges": edges}


class AnalyzeRequest(BaseModel):
    grammar_bnf: str = Field(..., description="BNF grammar, e.g. E -> E '+' T | T")
    start_symbol: str = Field(..., description="Start nonterminal, e.g. E")
    algorithm: str = Field("slr", description="slr or lalr")


@app.post("/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    algo = req.algorithm.lower()
    if algo not in ("slr", "lalr"):
        raise HTTPException(status_code=400, detail="algorithm must be slr or lalr")
    try:
        g = parse_bnf(req.grammar_bnf, start_symbol=req.start_symbol, limits=GrammarLimits())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    first = first_sets(g)
    follow = follow_sets(first, g)
    table = build_slr_table(g) if algo == "slr" else build_lalr_table(g)
    return {
        "algorithm": algo,
        "grammar": {
            "start": g.start,
            "end_marker": g.end_marker,
            "nonterminals": sorted(g.nonterminals),
            "terminals": sorted(g.terminals),
            "productions": [
                {"id": i, "lhs": lhs, "rhs": rhs, "text": rhs_str_g(g, i)}
                for i, (lhs, rhs) in enumerate(g.productions)
            ],
            "first": serialize_sets(first),
            "follow": serialize_sets(follow),
        },
        "table": _serialize_table(table),
    }


class ParseRequest(BaseModel):
    input: str = Field(..., description="Arithmetic expression")
    algorithm: str = Field("slr", description="slr or lalr")
    grammar_bnf: Optional[str] = Field(
        None, description="If provided, parse using this custom grammar (Advanced mode)."
    )
    start_symbol: Optional[str] = Field(
        None, description="Start nonterminal for custom grammar (required if grammar_bnf is set)."
    )
    allow_conflicts: bool = Field(
        False, description="If false, refuse to parse when the table has conflicts."
    )


@app.post("/parse")
def parse(req: ParseRequest) -> dict:
    algo = req.algorithm.lower()
    if algo not in ("slr", "lalr"):
        raise HTTPException(status_code=400, detail="algorithm must be slr or lalr")
    grammar: Optional[GrammarSpec] = None
    is_custom = bool(req.grammar_bnf)

    if is_custom:
        if not req.start_symbol:
            raise HTTPException(status_code=400, detail="start_symbol is required with grammar_bnf")
        try:
            grammar = parse_bnf(
                req.grammar_bnf or "",
                start_symbol=req.start_symbol,
                limits=GrammarLimits(),
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    try:
        if grammar is None:
            tokens = tokenize(req.input)
        else:
            tokens = tokenize_generic(req.input, grammar.terminals)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    table = build_slr_table(grammar) if algo == "slr" else build_lalr_table(grammar)
    if table.conflicts and not req.allow_conflicts:
        return {
            "algorithm": algo,
            "tokens": format_token_stream(tokens),
            "table": _serialize_table(table),
            "steps": [],
            "ast": None,
            "value": None,
            "error": "Grammar has conflicts; parsing is disabled unless allow_conflicts=true.",
        }

    vals = [t.value for t in tokens]
    root, steps, err = parse_with_trace(tokens, table, vals, grammar=grammar)

    value: Optional[float] = None
    if root is not None and not is_custom:
        try:
            value = evaluate_ast(root)
        except Exception:
            value = None

    return {
        "algorithm": algo,
        "tokens": format_token_stream(tokens),
        "table": _serialize_table(table),
        "steps": steps,
        "ast": ast_to_dict(root),
        "value": value,
        "error": err,
    }
