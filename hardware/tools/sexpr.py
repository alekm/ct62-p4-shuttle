"""Tiny S-expression reader/writer for KiCad files."""
import re
_tok = re.compile(r'\s*(\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+)')
class Sym(str): pass
def parse(text):
    pos, stack, cur = 0, [], []
    for m in _tok.finditer(text):
        t = m.group(1)
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        elif t.startswith('"'):
            cur.append(t[1:-1].replace('\\"', '"').replace('\\\\', '\\'))
        else:
            cur.append(Sym(t))
    return cur[0]
def dump(x, ind=0):
    if isinstance(x, list):
        inner = " ".join(dump(i) for i in x)
        return "(" + inner + ")"
    if isinstance(x, Sym): return str(x)
    if isinstance(x, (int, float)): return f"{x:g}" if isinstance(x, float) else str(x)
    return '"' + str(x).replace('\\', '\\\\').replace('"', '\\"') + '"'
def find(node, key): return [c for c in node if isinstance(c, list) and c and c[0] == key]
def first(node, key):
    r = find(node, key); return r[0] if r else None
