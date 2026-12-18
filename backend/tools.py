"""Safe, modular tool implementations for AKIRA AI.

No arbitrary shell execution. Security checks are strictly educational / authorized-input only.
"""
from __future__ import annotations

import ast
import math
import operator
import re
from typing import Any, Dict, List

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_SAFE_FUNCS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "round": round,
    "pi": math.pi,
    "e": math.e,
}


def safe_eval_math(expression: str) -> Dict[str, Any]:
    """Evaluate mathematical expressions safely using Python AST (never eval())."""
    expr = expression.strip().replace("^", "**")
    if len(expr) > 200:
        raise ValueError("Expression too long (max 200 chars).")
    tree = ast.parse(expr, mode="eval")

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in ("pi", "e"):
            return float(_SAFE_FUNCS[node.id])  # type: ignore[arg-type]
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
            return float(_SAFE_OPS[type(node.op)](_eval(node.operand)))
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("Exponent too large.")
            return float(_SAFE_OPS[type(node.op)](left, right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            fn = _SAFE_FUNCS[node.func.id]
            if not callable(fn):
                raise ValueError(f"Unsupported function: {node.func.id}")
            args = [_eval(a) for a in node.args]
            return float(fn(*args))
        raise ValueError(f"Unsupported syntax node: {type(node).__name__}")

    result = _eval(tree)
    return {"expression": expression, "result": int(result) if result.is_integer() else round(result, 10)}


def static_code_review(code: str, language: str = "python") -> Dict[str, Any]:
    """Perform static security and quality heuristics on user-supplied code."""
    lines = code.splitlines()
    findings: List[Dict[str, str]] = []
    checks = [
        (r"\beval\s*\(", "critical", "Avoid eval(): arbitrary code execution risk."),
        (r"\bexec\s*\(", "critical", "Avoid exec(): arbitrary code execution risk."),
        (r"subprocess\.(Popen|run|call)\(.*shell\s*=\s*True", "high", "Avoid shell=True in subprocess calls."),
        (r"innerHTML\s*=", "medium", "Potential XSS via innerHTML; sanitize input or use textContent."),
        (r"(api[_-]?key|secret|password)\s*=\s*['\"][^'\"]{6,}['\"]", "high", "Possible hardcoded secret detected."),
        (r"SELECT\s+.+\+\s*\w+", "high", "Possible SQL concatenation; use parameterized queries."),
        (r"TODO|FIXME", "info", "Unresolved TODO/FIXME comment found."),
    ]
    for idx, line in enumerate(lines, start=1):
        for pattern, severity, message in checks:
            if re.search(pattern, line, flags=re.IGNORECASE):
                findings.append({"line": str(idx), "severity": severity, "message": message})
    return {
        "language": language,
        "line_count": len(lines),
        "char_count": len(code),
        "findings": findings,
        "score": max(0, 100 - sum(25 if f["severity"] == "critical" else 15 if f["severity"] == "high" else 8 if f["severity"] == "medium" else 2 for f in findings)),
    }


def analyze_document(text: str) -> Dict[str, Any]:
    """Compute structural metrics and top keywords from a supplied document."""
    words = re.findall(r"[\w\u0980-\u09FF]+", text.lower())
    sentences = [s.strip() for s in re.split(r"[.!?।]+", text) if s.strip()]
    stop = {"the", "and", "for", "that", "this", "with", "from", "are", "was", "have", "you", "your", "can", "will", "not", "but", "into", "about", "which", "when", "what"}
    freq: Dict[str, int] = {}
    for w in words:
        if len(w) > 3 and w not in stop:
            freq[w] = freq.get(w, 0) + 1
    top_keywords = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:10]
    reading_minutes = max(1, round(len(words) / 200))
    return {
        "characters": len(text),
        "words": len(words),
        "sentences": len(sentences),
        "reading_time_minutes": reading_minutes,
        "top_keywords": [{"word": k, "count": v} for k, v in top_keywords],
    }


def audit_password_entropy(password: str) -> Dict[str, Any]:
    """Estimate password entropy locally without storing or logging the value."""
    charset = 0
    if re.search(r"[a-z]", password):
        charset += 26
    if re.search(r"[A-Z]", password):
        charset += 26
    if re.search(r"\d", password):
        charset += 10
    if re.search(r"[^a-zA-Z0-9]", password):
        charset += 32
    entropy = round(len(password) * math.log2(charset), 2) if charset and password else 0.0
    if entropy < 36:
        strength = "Weak"
    elif entropy < 60:
        strength = "Moderate"
    elif entropy < 80:
        strength = "Strong"
    else:
        strength = "Very Strong"
    return {
        "length": len(password),
        "entropy_bits": entropy,
        "strength": strength,
        "note": "Checked in memory only; never stored or logged.",
    }
