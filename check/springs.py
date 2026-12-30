"""Which spring joints rest inside a collider they are tested against. python3 -I springs.py model.vrm"""
import json, struct, sys, math
b = open(sys.argv[1], 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); N = g['nodes']; up = {c: i for i, n in enumerate(N) for c in n.get('children', [])}
turned = [n.get('name') for n in N if any(abs(q) > 1e-4 for q in n.get('rotation', [0, 0, 0, 1])[:3])]
def at(i):
    p = [0, 0, 0]
    while i is not None: p = [a + c for a, c in zip(p, N[i].get('translation', [0, 0, 0]))]; i = up.get(i)
    return p
S = g['extensions'].get('VRMC_springBone') or sys.exit('No springs.'); C = S['colliders']; gaps = []
print('turned nodes', len(turned))
for s in S['springs']:
    J = s['joints']; P = [at(j['node']) for j in J]; gaps += [math.dist(a, c) for a, c in zip(P, P[1:])]
    for k in range(1, len(J)):   # a section's own settings are on its first joint
        r = J[k - 1].get('hitRadius', 0)
        for gi in s.get('colliderGroups', []):
            for ci in S['colliderGroups'][gi]['colliders']:
                c = C[ci]; kind, q = next(iter(c['shape'].items())); o = at(c['node']); a = [x + y for x, y in zip(o, q['offset'])]; e = [x + y for x, y in zip(o, q.get('tail', q['offset']))]
                d = [y - x for x, y in zip(a, e)]; L = sum(x * x for x in d); t = max(0, min(1, sum((p - x) * y for p, x, y in zip(P[k], a, d)) / L)) if L else 0
                deep = r + q['radius'] - math.dist(P[k], [x + t * y for x, y in zip(a, d)])
                if deep > 5e-4: print('INSIDE', s.get('name'), N[J[k]['node']].get('name'), 'joint', k, N[c['node']].get('name'), kind, round(deep * 1000, 1), 'mm')
print('springs', len(S['springs']), 'hit radius', {j.get('hitRadius') for s in S['springs'] for j in s['joints']}, 'gap mm', round(min(gaps) * 1000), round(max(gaps) * 1000))
