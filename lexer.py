"""Lexical analyzer for arithmetic expressions."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import FrozenSet, List, Sequence


@dataclass(frozen=True)
class Token:
    kind: str  # NUM, +, -, *, /, (, )
    value: str


def tokenize(source: str) -> List[Token]:
    """Tokenize input; whitespace is ignored."""
    s = source.strip()
    if not s:
        return []

    tokens: List[Token] = []
    i = 0
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue
        if s[i].isdigit() or (s[i] == "." and i + 1 < len(s) and s[i + 1].isdigit()):
            j = i
            while j < len(s) and (s[j].isdigit() or s[j] == "."):
                j += 1
            tokens.append(Token("NUM", s[i:j]))
            i = j
            continue
        ch = s[i]
        if ch in "+-*/()":
            tokens.append(Token(ch, ch))
            i += 1
            continue
        raise ValueError(f"Unexpected character {ch!r} at position {i}")

    return tokens


def tokens_to_symbols(tokens: List[Token]) -> List[str]:
    """Map lexer tokens to grammar terminal symbols."""
    return [t.kind for t in tokens]


def format_token_stream(tokens: List[Token]) -> List[dict]:
    return [{"kind": t.kind, "value": t.value} for t in tokens]


_RE_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def tokenize_generic(source: str, terminals: Sequence[str]) -> List[Token]:
    """
    Tokenize using a small canned set derived from `terminals`.

    Supported terminal classes:
    - 'num' : numbers like 12, 3.5
    - 'id'  : identifiers / keywords (if the word matches a terminal, it is that terminal; otherwise 'id')
    - literal punctuation terminals like '+', '(', '==', etc.

    Whitespace is ignored.
    """
    s = source.strip()
    if not s:
        return []

    terms: FrozenSet[str] = frozenset(terminals)
    punct = sorted(
        [t for t in terms if not re.fullmatch(r"[a-z][a-z0-9_]*", t) and t != "$"],
        key=len,
        reverse=True,
    )

    out: List[Token] = []
    i = 0
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue

        if s[i].isdigit() or (s[i] == "." and i + 1 < len(s) and s[i + 1].isdigit()):
            j = i
            while j < len(s) and (s[j].isdigit() or s[j] == "."):
                j += 1
            if "num" not in terms:
                raise ValueError("Grammar does not define terminal 'num' but input contains a number.")
            out.append(Token("num", s[i:j]))
            i = j
            continue

        m = _RE_IDENT.match(s, i)
        if m:
            word = m.group(0)
            w = word.lower()
            if w in terms:
                out.append(Token(w, word))
            elif "id" in terms:
                out.append(Token("id", word))
            else:
                raise ValueError(
                    f"Unexpected identifier {word!r} at position {i}. Grammar has no 'id' terminal."
                )
            i = m.end()
            continue

        matched = None
        for p in punct:
            if s.startswith(p, i):
                matched = p
                break
        if matched is not None:
            out.append(Token(matched, matched))
            i += len(matched)
            continue

        raise ValueError(f"Unexpected character {s[i]!r} at position {i}")

    return out
