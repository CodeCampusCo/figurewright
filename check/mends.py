"""The list of tries at a character's faults, which counts them: characters/<character>/mends.json.

    python3 check/mends.py <character>
    python3 check/mends.py <character> try "<part>" "<place>" "<fault>" "<cause, and how it was made sure of>" "<what is changed>" "<what should be seen after it>"
    python3 check/mends.py <character> kept|undone "<what was seen>"

The first shows every fault with the tries that are left. The second is written before a try, the third after it. Kept or undone, a try is spent. A part is a step of the table in "Handing over" in SKILL.md, such as "head mouths", or a garment, through all its steps; always give it the same name. A step begun anew goes on under its name with "anew" after it: once, and only for a fault in an important place or of a feature of the face. Whether that fault has stopped, as SKILL.md asks, is for whoever begins to see. A place is a joint of motions/poses.json without its side, such as knee, or one of the others below: both sides are one fault. Give the same fault the same words each time: this list cannot tell that a new name means an old fault, so the tries of a whole part are limited as well. A fault that comes back after it was kept as mended is not tried again either: this list cannot see that, so whoever reads it has to."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FACE = "brow", "eye", "nose", "mouth", "ear", "cheek", "jaw line", "chin"
MORE = *FACE, "skull", "hip", "hand", "foot", "trunk", "arm", "leg", "garment", "hair"
IMPORTANT = "shoulder", "elbow", "waist", "neck", "thigh", "knee"
TRIES, OTHERS, PART = 4, 2, 8      # tries for a fault in an important place, in any other, and for all faults of a part together: chosen, not measured


def left(tries, part, place, fault):
    """Tries left for a fault and for its part, and why no more may be made, if so."""
    own = [t for t in tries if (t["part"], t["place"], t["fault"]) == (part, place, fault)]
    of = TRIES if place in IMPORTANT else OTHERS
    mine, all_ = of - len(own), PART - sum(t["part"] == part for t in tries)
    stop = "no tries left" if mine < 1 else "no tries left for the part" if all_ < 1 else "two undone in a row" if [t["end"] for t in own[-2:]] == ["undone"] * 2 else ""
    return mine, of, all_, stop


def show(tries):
    for part, place, fault in dict.fromkeys((t["part"], t["place"], t["fault"]) for t in tries):
        mine, of, all_, stop = left(tries, part, place, fault)
        print(f"{part}, {place}: {fault}. {mine} of {of} left, {all_} of {PART} for the part" + (f". STOP, {stop}: keep the best build and report it" if stop else ""))
        for i, t in enumerate([t for t in tries if (t["part"], t["place"], t["fault"]) == (part, place, fault)], 1):
            print(f"  {i}. {t['end'] or 'OPEN'}. Cause: {t['cause']}. Changed: {t['change']}. Expected: {t['expected']}." + (f" Seen: {t['seen']}." if t["end"] else ""))


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    folder, what, rest = os.path.join(HERE, "../characters", sys.argv[1]), sys.argv[2:3], [text.strip() for text in sys.argv[3:]]
    if not os.path.isdir(folder): sys.exit(f"no character {sys.argv[1]}")
    file = os.path.join(folder, "mends.json")
    tries = json.load(open(file)) if os.path.exists(file) else []
    is_open = bool(tries) and not tries[-1]["end"]
    if what == ["try"] and len(rest) == 6 and all(rest):
        part, place, fault = rest[:3]
        places = {place.split()[-1] for p in json.load(open(os.path.join(HERE, "../motions/poses.json"))) for place in p["look"]} | set(MORE)
        if place not in places: sys.exit(f"no place {place}; there are: {', '.join(sorted(places))}")
        if is_open: sys.exit("the last try is still open: say kept or undone first")
        first = part.removesuffix(" anew")
        if "anew" in part and ("anew" in first or not any(t["part"] == first and t["place"] in (*IMPORTANT, *FACE) for t in tries)): sys.exit("a step is begun anew once, and only for a fault in an important place or of a feature of the face: report the fault")
        if stop := left(tries, part, place, fault)[3]: sys.exit(f"STOP, {stop}: keep the best build and report the fault")
        tries.append(dict(zip(("part", "place", "fault", "cause", "change", "expected"), rest), end="", seen=""))
    elif what in (["kept"], ["undone"]) and len(rest) == 1 and rest[0]:
        if not is_open: sys.exit("no try is open")
        tries[-1].update(end=what[0], seen=rest[0])
    elif what: sys.exit(__doc__)
    if what:
        with open(file + ".new", "w") as new: json.dump(tries, new, indent=1, ensure_ascii=False)
        os.replace(file + ".new", file)
    show(tries)


if __name__ == "__main__": main()
