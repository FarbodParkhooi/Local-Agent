import ast, operator, math

_BINOPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCS = {"sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
          "log": math.log, "log10": math.log10, "exp": math.exp, "abs": abs,
          "factorial": math.factorial, "gcd": math.gcd, "lcm": math.lcm}
_CONSTS = {"pi": math.pi, "e": math.e}

def calculate(expression: str) -> str:
    """Safely evaluate a math expression.

    Supports + - * / % **, parentheses, functions: sqrt sin cos tan log log10 exp abs
    factorial gcd lcm, constants pi e. Example: "2 + 3*sqrt(16)" or "sin(pi/2)".

    Args:
        expression: Math expression as a string.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        return f"ERROR: invalid syntax — {e}"

    def ev(n):
        if isinstance(n, ast.Expression):        return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.Name) and n.id in _CONSTS:  return _CONSTS[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _BINOPS:
            return _BINOPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UNARY:
            return _UNARY[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            if n.func.id not in _FUNCS:
                raise ValueError(f"unknown function: {n.func.id}")
            return _FUNCS[n.func.id](*[ev(a) for a in n.args])
        raise ValueError(f"unsupported: {ast.dump(n)[:60]}")

    try:
        r = ev(tree)
    except ZeroDivisionError:
        return "ERROR: division by zero"
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"
    if isinstance(r, float) and r.is_integer(): r = int(r)
    return f"{expression} = {r}"
