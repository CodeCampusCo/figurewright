"""How each character's hair springs are set. python3 -I chains.py a.vrm ..."""
import json, struct, sys, math, collections
for f in sys.argv[1:]:
    b = open(f, 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); N = g['nodes']; up = {c: i for i, n in enumerate(N) for c in n.get('children', [])}; E = g.get('extensions', {})
    head = next((h['node'] for h in E['VRM']['humanoid']['humanBones'] if h['bone'] == 'head'), None) if 'VRM' in E else E['VRMC_vrm']['humanoid']['humanBones']['head']['node']
    def under(i):
        while i is not None:
            if i == head: return True
            i = up.get(i)
    ln = lambda i: math.sqrt(sum(x * x for x in N[i].get('translation', [0, 0, 0]))); rows = collections.Counter()
    def add(chain, s): 
        L = [ln(c) for c in chain[1:]]; rows[(len(chain), round(sum(L) * 100), *[tuple(round(x, 2) for x in (v if isinstance(v, list) else [v])) for v in s])] += 1
    if 'VRM' in E:
        for x in E['VRM'].get('secondaryAnimation', {}).get('boneGroups', []):
            for r in x['bones']:
                if not under(r): continue
                c = [r]
                while N[c[-1]].get('children'): c.append(N[c[-1]]['children'][0])
                add(c, (x['stiffiness'], x['dragForce'], x['gravityPower'], x['hitRadius']))
    else:
        for x in E.get('VRMC_springBone', {}).get('springs', []):
            J = x['joints']
            if under(J[0]['node']): add([j['node'] for j in J], [list(dict.fromkeys(round(j.get(k, d), 2) for j in J[:-1])) for k, d in (('stiffness', 1), ('dragForce', .5), ('gravityPower', 0), ('hitRadius', 0))])
    print('\n' + f.split('/')[-1], 'VRM0' if 'VRM' in E else 'VRM1', '| chains x (joints, cm, stiffness, drag, gravity, radius)')
    for k, n in sorted(rows.items(), key=lambda r: -r[0][1])[:9]: print('  ', n, 'x', k)
