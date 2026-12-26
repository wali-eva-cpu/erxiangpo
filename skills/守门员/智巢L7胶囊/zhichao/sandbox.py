"""受限 AST 沙盒：只允许白名单节点，禁用 import/属性/文件/网络，带超时。"""
import ast
import sys
import time

ALLOWED_CALLS = {"len", "range", "min", "max", "abs", "enumerate", "list", "dict", "set", "int", "float", "bool", "sum", "sorted"}
ALLOWED_NODES = tuple(getattr(ast, n) for n in [
    "Module", "FunctionDef", "arguments", "arg", "Return", "Assign", "For", "While", "If", "AugAssign",
    "Compare", "Call", "Name", "Constant", "Subscript", "List", "Tuple", "Dict", "Set",
    "BinOp", "UnaryOp", "BoolOp", "Break", "Continue", "Expr", "Pass", "keyword",
    "Add", "Sub", "Mult", "Div", "FloorDiv", "Mod", "Pow", "USub", "UAdd", "Not", "And", "Or",
    "Lt", "LtE", "Gt", "GtE", "Eq", "NotEq", "In", "NotIn", "Is", "IsNot",
    "Load", "Store", "ListComp", "comprehension", "IfExp", "JoinedStr", "FormattedValue",
    "Starred", "Slice", "BitAnd", "BitOr", "LShift", "RShift", "DictComp", "SetComp", "GeneratorExp",
])

SAFE_BUILTINS = {k: __builtins__[k] if isinstance(__builtins__, dict) else getattr(__builtins__, k)
                 for k in ALLOWED_CALLS}
SAFE_BUILTINS.update({"True": True, "False": False, "None": None})


class SandboxError(Exception):
    pass


def validate(tree: ast.AST):
    defined = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise SandboxError(f"禁用的语法节点：{type(node).__name__}")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or (node.func.id not in ALLOWED_CALLS and node.func.id not in defined):
                raise SandboxError("只允许调用白名单函数")
            if node.keywords and any(k.arg is None for k in node.keywords):
                raise SandboxError("不允许 **kwargs 解包")
        if isinstance(node, ast.Attribute):
            raise SandboxError("不允许属性访问")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise SandboxError("不允许导入")


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def compile_safe(source: str):
    tree = ast.parse(source)
    validate(tree)
    code = compile(tree, "<capsule>", "exec")
    return code


def run_code(code, func_name: str, args: tuple, timeout_s: float = 2.0):
    """白名单沙盒里执行；Windows 没有 SIGALRM，用 sys.settrace 逐行计时超时。"""
    env = {"__builtins__": dict(SAFE_BUILTINS)}
    t0 = time.perf_counter()

    def _tracer(frame, event, arg):
        if event == "line" and time.perf_counter() - t0 > timeout_s:
            raise _Timeout()
        return _tracer

    sys.settrace(_tracer)
    try:
        exec(code, env)
        fn = env.get(func_name)
        if not callable(fn):
            raise SandboxError("没有生成目标函数")
        return fn(*args)
    except _Timeout:
        raise SandboxError("单测超时")
    finally:
        sys.settrace(None)