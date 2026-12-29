"""Prints only what is outside the limits. judge.py spec.json report.json [report.json ...]"""
import json, sys
S = json.load(open(sys.argv[1])); L = S["limits"]
for path in sys.argv[2:]:
    r = json.loads(open(path).read()); r = json.loads(r) if isinstance(r, str) else r; bad = []
    for v, x in r.items():
        k = L["looseness"] if v in L["loose"] else 1
        def need(what, off, limit):
            if off > limit * k: bad.append((off / limit / k, f"{v}: {what}"))
        need(f"outline off by {x['edge95']:.1f} px at worst rows (largest {x['edgeWorst'][0]} at v {x['edgeWorst'][1]} {x['edgeWorst'][2]})", x["edge95"], L["outline95"])
        need(f"hair area agrees only {x['hair']:.2f}", 1 - x["hair"], 1 - L["hair"])
        for f, y in x["features"].items():
            if "missing" in y: bad.append((9, f"{v}: {f} not found in the {y['missing']}")); continue
            if "off95" in y: need(f"{f} contour off by {y['off95']} px (worst {y['worst'][0]:+} at v {y['worst'][1]})", y["off95"], L["contour95"]); continue
            if "width" in y:
                for n in ("width", "height"): a, b = y[n]; need(f"{f} {n} {b} against {a}", max(0, abs(b - a) - 1.5) / a, L["size"])
                for n in ("dx", "dy"): need(f"{f} {n} {y[n]:+}", abs(y[n]), L["place"])
                if not y["clear"]: bad.append((1.5, f"{v}: {f} is touched or covered by hair, in the drawing it is clear"))
            lo, hi = L["area"]; a = y["area"]; need(f"{f} area {a:.2f} of the drawing's", max(lo - a, a - hi, 0) * 10 + (0 if lo <= a <= hi else 1), .999 if not lo <= a <= hi else 1)
    print(f"{path.split('/')[-1]}: {'PASS' if not bad else str(len(bad)) + ' outside the limits'}")
    for w, t in sorted(bad, reverse=True): print("  -", t)
