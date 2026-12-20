import ast
import math
import operator
import os
import socket

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="k8s-demo backend", version="1.1.0")

POD_NAME = os.getenv("POD_NAME", socket.gethostname())

MAX_EXPRESSION_LENGTH = 200
MAX_ABS_EXPONENT = 100
MAX_ABS_RESULT = 1e15

BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


class CalcError(ValueError):
    pass


class CalculationRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=MAX_EXPRESSION_LENGTH)


def normalize_expression(raw: str) -> str:
    return (
        raw.strip()
        .replace("−", "-")
        .replace("×", "*")
        .replace("÷", "/")
        .replace(",", ".")
    )


def _evaluate(node: ast.AST):
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise CalcError("некорректное выражение")
        return node.value

    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPS:
        return UNARY_OPS[type(node.op)](_evaluate(node.operand))

    if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPS:
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        op_type = type(node.op)

        if op_type is ast.Pow:
            if abs(right) > MAX_ABS_EXPONENT:
                raise CalcError("слишком большое число")
            if left != 0 and abs(right) * math.log10(abs(left)) > 15.5:
                raise CalcError("слишком большое число")

        if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
            raise CalcError("деление на ноль")

        try:
            result = BINARY_OPS[op_type](left, right)
        except (OverflowError, ZeroDivisionError, ValueError):
            raise CalcError("слишком большое число") from None

        if isinstance(result, complex):
            raise CalcError("некорректное выражение")
        if abs(result) > MAX_ABS_RESULT:
            raise CalcError("слишком большое число")
        return result

    raise CalcError("некорректное выражение")


def normalize_result(value):
    if isinstance(value, float):
        if value.is_integer():
            return int(value)
        return round(value, 10)
    return value


def evaluate(raw: str):
    expression = normalize_expression(raw)
    if not expression:
        raise CalcError("пустое выражение")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError):
        raise CalcError("некорректное выражение") from None
    return normalize_result(_evaluate(tree))


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/calc")
def calculate(payload: CalculationRequest):
    try:
        result = evaluate(payload.expression)
    except CalcError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"expression": payload.expression.strip(), "result": result, "pod": POD_NAME}
