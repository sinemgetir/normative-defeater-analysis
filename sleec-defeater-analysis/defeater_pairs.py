"""
Count order-dependent defeater pairs in SLEEC rule sets.

A pair of defeaters (i, j), with j later than i in the same rule, is
ORDER-DEPENDENT if
  (a) there is a state in which the rule's trigger condition, the
      condition of i and the condition of j all hold, no defeater
      after j holds, and all declared measure relations are respected
      (so j actually overrides i there), checked with Z3; and
  (b) i and j prescribe different outcomes: different alternative
      responses, or one cancels the obligation and the other gives a
      response.
In such a state the outcome is decided by clause order alone.

Usage: python3 -I defeater_pairs.py GRAMMAR FILE [FILE ...] [--verbose]
"""
import sys
import re
from textx import metamodel_from_file
import z3


def cname(o):
    return o.__class__.__name__


class Analyzer:
    def __init__(self, model, text):
        self.m = model
        self.text = text
        self.vars = {}      # measure name -> z3 var
        self.scales = {}    # measure name -> list of param names
        self.consts = {}    # constant name -> int
        self.base = []      # domain constraints
        for d in model.definitions:
            k = cname(d)
            if k == "BoolMeasure":
                self.vars[d.name] = z3.Bool(d.name)
            elif k == "NumMeasure":
                self.vars[d.name] = z3.Int(d.name)
            elif k == "ScalarMeasure":
                v = z3.Int(d.name)
                params = [p.name for p in d.type.scaleParams]
                self.vars[d.name] = v
                self.scales[d.name] = params
                self.base += [v >= 0, v < len(params)]
        for d in model.definitions:
            if cname(d) == "Constant":
                self.consts[d.name] = self.value(d.value)
        # measure relations declared in the relation block
        rb = getattr(model, "relBlock", None)
        if rb is not None:
            for r in rb.relations:
                k = cname(r)
                if k == "MeasureRel":
                    a, b = self.bexp(r.lhs), self.bexp(r.rhs)
                    rel = r.rel
                    if rel == "imply":
                        self.base.append(z3.Implies(a, b))
                    elif rel == "mutualExclusive":
                        self.base.append(z3.Not(z3.And(a, b)))
                    elif rel == "iff":
                        self.base.append(a == b)
                    elif rel == "opposite":
                        self.base.append(a == z3.Not(b))
                elif k == "MeasureInv":
                    self.base.append(self.bexp(r.expr))
                # event relations and timed relations do not constrain
                # a single state's measures; they are ignored.

    # ---- expressions -------------------------------------------------
    def value(self, v):
        if getattr(v, "constant", None) is not None:
            return self.value(v.constant.value)
        return int(v.value)

    def nexp(self, e):
        k = cname(e)
        if k == "NumTerminal":
            if getattr(e, "value", None) is not None:
                return z3.IntVal(self.value(e.value))
            ref = e.ID
            if cname(ref) == "Constant":
                return z3.IntVal(self.consts[ref.name])
            return self.vars[ref.name]
        if k == "NumBinOp":
            l, r = self.nexp(e.lhs), self.nexp(e.rhs)
            return {"+": l + r, "-": l - r, "*": l * r}[e.op]
        raise ValueError("num " + k)

    @staticmethod
    def rel(op, l, r):
        return {"<=": l <= r, ">=": l >= r, "<>": l != r,
                "<": l < r, ">": l > r, "=": l == r}[op]

    def sterm(self, t, other):
        # returns (z3 int expr) for a scalar terminal; params are mapped
        # to their index in the scale of the measure they are compared with
        if getattr(t, "ID", None) is not None:
            return self.vars[t.ID.name]
        name = t.value.name
        scale = self.scales.get(other) if other else None
        if scale is None or name not in scale:
            # fall back: find any scale containing the parameter
            for ps in self.scales.values():
                if name in ps:
                    scale = ps
                    break
        return z3.IntVal(scale.index(name))

    def bexp(self, e):
        k = cname(e)
        if k == "BoolTerminal":
            if getattr(e, "ID", None) is not None:
                return self.vars[e.ID.name]
            return z3.BoolVal(e.value == "true")
        if k == "Negation":
            return z3.Not(self.bexp(e.expr))
        if k == "BoolBinaryOp":
            l, r = self.bexp(e.lhs), self.bexp(e.rhs)
            return z3.And(l, r) if e.op == "and" else z3.Or(l, r)
        if k == "NumericalOp":
            # the grammar may parse a scale comparison such as
            # ({distress} = low) as numeric; detect and treat as scalar
            def scal(t):
                if cname(t) != "NumTerminal" or getattr(t, "ID", None) is None:
                    return None
                return cname(t.ID)
            ls, rs = scal(e.lhs), scal(e.rhs)
            if ls in ("ScalarMeasure", "ScaleParam") or rs in ("ScalarMeasure", "ScaleParam"):
                def sval(t, other):
                    if cname(t.ID) == "ScalarMeasure":
                        return self.vars[t.ID.name]
                    name = t.ID.name
                    scale = self.scales.get(other)
                    if scale is None or name not in scale:
                        for ps in self.scales.values():
                            if name in ps:
                                scale = ps
                                break
                    return z3.IntVal(scale.index(name))
                lm = e.lhs.ID.name if ls == "ScalarMeasure" else None
                rm = e.rhs.ID.name if rs == "ScalarMeasure" else None
                return self.rel(e.op, sval(e.lhs, rm), sval(e.rhs, lm))
            return self.rel(e.op, self.nexp(e.lhs), self.nexp(e.rhs))
        if k == "ScalarBinaryOp":
            lm = e.lhs.ID.name if getattr(e.lhs, "ID", None) is not None else None
            rm = e.rhs.ID.name if getattr(e.rhs, "ID", None) is not None else None
            l = self.sterm(e.lhs, rm)
            r = self.sterm(e.rhs, lm)
            return self.rel(e.op, l, r)
        raise ValueError("bool " + k)

    # ---- helpers -----------------------------------------------------
    def src(self, node):
        s = self.text[node._tx_position:node._tx_position_end]
        return re.sub(r"\s+", " ", s).strip()

    def outcome(self, d):
        return "CANCEL" if d.response is None else self.src(d.response)

    def sat(self, fs):
        s = z3.Solver()
        s.add(*self.base)
        s.add(*fs)
        return s.check() == z3.sat

    # ---- analysis ----------------------------------------------------
    def chains(self, response, ctx):
        """yield (defeater list, context) for a response and nested ones"""
        ds = list(response.defeater) if response.defeater else []
        if ds:
            yield ds, ctx
        for idx, d in enumerate(ds):
            inner = d.response
            if inner is not None and getattr(inner, "defeater", None):
                later = [z3.Not(self.bexp(x.expr)) for x in ds[idx + 1:]]
                yield from self.chains(inner, ctx + [self.bexp(d.expr)] + later)

    def rule(self, r):
        ctx = [self.bexp(r.condition)] if r.condition is not None else []
        res = {"multi": False, "pairs": 0, "overlap_same": 0, "order_dep": []}
        for ds, c in self.chains(r.response, ctx):
            if len(ds) < 2:
                continue
            res["multi"] = True
            g = [self.bexp(d.expr) for d in ds]
            for i in range(len(ds)):
                for j in range(i + 1, len(ds)):
                    res["pairs"] += 1
                    later = [z3.Not(x) for x in g[j + 1:]]
                    if not self.sat(c + [g[i], g[j]] + later):
                        continue
                    if self.outcome(ds[i]) == self.outcome(ds[j]):
                        res["overlap_same"] += 1
                    else:
                        # shape of the overlap: is one condition a special
                        # case of the other (within the rule's context)?
                        later_in_earlier = not self.sat(c + [g[j], z3.Not(g[i])])
                        earlier_in_later = not self.sat(c + [g[i], z3.Not(g[j])])
                        if later_in_earlier:
                            shape = "nested: later is a special case"
                        elif earlier_in_later:
                            shape = "nested: earlier is a special case"
                        else:
                            shape = "crossing"
                        res["order_dep"].append(
                            (self.src(ds[i]), self.src(ds[j]), shape))
        return res


def analyze(mm, path, verbose=False):
    text = open(path).read()
    model = mm.model_from_str(text)
    a = Analyzer(model, text)
    rules = model.ruleBlock.rules
    out = {"rules": len(rules), "defeaters": 0, "multi": 0, "pairs": 0,
           "overlap_same": 0, "order_pairs": 0, "order_rules": 0,
           "crossing": 0, "crossing_rules": 0}
    for r in rules:
        out["defeaters"] += len(r.response.defeater or [])
        res = a.rule(r)
        out["multi"] += res["multi"]
        out["pairs"] += res["pairs"]
        out["overlap_same"] += res["overlap_same"]
        out["order_pairs"] += len(res["order_dep"])
        out["order_rules"] += bool(res["order_dep"])
        cross = [t for t in res["order_dep"] if t[2] == "crossing"]
        out["crossing"] += len(cross)
        out["crossing_rules"] += bool(cross)
        if verbose and res["order_dep"]:
            print("  " + r.name + ":")
            for x, y, shape in res["order_dep"]:
                print("     earlier: " + x)
                print("     later  : " + y)
                print("     shape  : " + shape)
    return out


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    verbose = "--verbose" in sys.argv
    mm = metamodel_from_file(args[0])
    print("file\trules\tdefeaters\trules>=2def\tpairs\toverlap_same\torder_pairs\torder_rules\tcrossing_pairs\tcrossing_rules")
    for p in args[1:]:
        if verbose:
            print("== " + "/".join(p.split("/")[-2:]))
        o = analyze(mm, p, verbose)
        print("{}\t{rules}\t{defeaters}\t{multi}\t{pairs}\t{overlap_same}\t{order_pairs}\t{order_rules}\t{crossing}\t{crossing_rules}".format(p.split("/")[-1], **o))
