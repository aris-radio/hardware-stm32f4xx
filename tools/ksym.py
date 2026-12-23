"""Minimal reader of KiCad S-expressions and symbol libraries."""
import re


def parse(text):
    stack = [[]]
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text):
        if t == "(": stack.append([])
        elif t == ")":
            y = stack.pop(); stack[-1].append(y)
        else: stack[-1].append(t)
    return stack[0][0]


def dump(n, depth=0):
    if not isinstance(n, list): return n
    if all(not isinstance(x, list) for x in n): return "(" + " ".join(n) + ")"
    out = "(" + n[0]
    for x in n[1:]:
        out += "\n" + "  " * (depth + 1) + dump(x, depth + 1) if isinstance(x, list) else " " + x
    return out + ")"


def get(n, key):
    return next((x for x in n if isinstance(x, list) and x[0] == key), None)


class Library:
    def __init__(self, folder):
        self.folder, self.cache = folder, {}

    def symbol(self, lib_id, folder=None):
        """Flattened symbol (extends resolved), named lib_id."""
        lib, name = lib_id.split(":")
        if lib not in self.cache:
            root = parse(open("%s/%s.kicad_sym" % (folder or self.folder, lib), encoding="utf-8").read())
            self.cache[lib] = {s[1].strip('"'): s for s in root if isinstance(s, list) and s[0] == "symbol"}
        s = self.cache[lib][name]
        base = get(s, "extends")
        if base:
            parent = base[1].strip('"')
            p = self.cache[lib][parent]
            props = {x[1]: x for x in s if x[0] == "property"}
            out = [x for x in p if not (isinstance(x, list) and x[0] == "property" and x[1] in props)]
            out = out[:2] + list(props.values()) + out[2:]
            s = [["symbol", '"%s"' % x[1].strip('"').replace(parent, name, 1)] + x[2:] if isinstance(x, list) and x[0] == "symbol" else x for x in out]
        return ["symbol", '"%s"' % lib_id] + s[2:]

    @staticmethod
    def pins(sym):
        """number -> (name, type, x, y, angle) in library coordinates (y up)."""
        out = {}
        for unit in sym:
            if isinstance(unit, list) and unit[0] == "symbol":
                for p in unit:
                    if isinstance(p, list) and p[0] == "pin":
                        at = get(p, "at")
                        out[get(p, "number")[1].strip('"')] = (get(p, "name")[1].strip('"'), p[1], float(at[1]), float(at[2]), int(float(at[3])))
        return out
