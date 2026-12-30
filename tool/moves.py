"""How each piece moves: reads "moves" in parts.json. The first entry that fits a piece counts, and a piece that none fits fails the build."""
import re, sys

OWN = "^(Body$|Neck$|Hand_|Finger_)"   # the names that the tool's own part makers give: these need no entry
GONE = "whole wear stiff legs body digits".split()
def fail(wrong):
    if wrong: sys.exit("\n".join("MOVES " + w for w in wrong))

def sort(S, names, others, bones):
    """names: the pieces that need an entry. others: those that have their weights already. Gives (piece, its entry, the pieces it is like), each after those it is like."""
    moves = S.get("moves", []); wrong = [f'"{k}" is no longer read: say it in "moves"' for k in GONE if k in S]
    for i, e in enumerate(moves):
        say = lambda what: wrong.append(f"entry {i + 1} ({e.get('parts')}): {what}")
        for k in e:
            if k not in ("parts", "with", "like"): say(f'there is no key "{k}"')
        if "parts" not in e: say('"parts" is missing')
        if ("with" in e) == ("like" in e): say('give either "with" or "like"')
        if "with" in e and e["with"] not in ("skin", "trunk", *bones): say(f'"with" is skin, trunk or a bone, and there is no bone "{e["with"]}"')
        for k in ("parts", "like"):
            try: re.compile(e.get(k, ""))
            except re.error as x: say(f'"{k}" is not a pattern: {x}')
    fail(wrong); mine = {}
    for i, e in enumerate(moves):
        fits = [n for n in names if re.search(e["parts"], n)]; took = [n for n in fits if n not in mine]; mine.update((n, e) for n in took)
        if fits and not took: wrong.append(f"entry {i + 1} ({e['parts']}) never counts: entries before it take {', '.join(fits[:4])}")
        print("MOVES", i + 1, *(f"{k} {e[k]}," for k in ("with", "like") if k in e), *([len(took), "pieces:", *took] if took else ["WARNING: no piece fits", e["parts"]]))
    wrong += [f'no entry fits {n}: add one with "with" (skin, trunk or a bone) or "like" (another piece)' for n in names if n not in mine]
    like = {n: [m for m in (*names, *others) if m != n and re.search(e["like"], m)] for n, e in mine.items() if "like" in e}
    wrong += [f"{n} is like {mine[n]['like']}, which names no other piece" for n, near in like.items() if not near]
    done = []
    def visit(n, way):
        if n in way: fail(["these are like each other in a loop: " + ", ".join([*way[way.index(n):], n])])
        if n in mine and n not in done: [visit(m, [*way, n]) for m in like.get(n, [])]; done.append(n)
    for n in names: visit(n, [])
    fail(wrong); return [(n, mine[n], like.get(n, [])) for n in done]
