"""Read-only locator for the pinned KER STEP. Python 3.9+, standard library.
Run python3 locate.py "OpenArm KER.STEP" to emit evidence.json's geometry field.
Numbers in paths are NAUO suffixes, slash separates child occurrences.
This is a reducer for one AP203 export, not a general STEP importer.
"""
import hashlib, itertools, json, math, re, sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

digest = "f9fdb476bb460ca396511bdde9d528ea7bc9d15a145963cfa0e4816240dcd17a"
raw = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest() != digest:
    sys.exit("Unexpected STEP SHA256")
if not __debug__:
    sys.exit("Run without -O")
data = {int(i): b.strip() for i,b in re.findall(r"#(\d+)\s*=\s*([^;]+);",raw.decode("latin1"))}
def refs(i): return list(map(int,re.findall(r"#(\d+)",data[i])))
def kind(i): return data[i].split()[0]
def label(i): return data[i].split("'")[1]
def vec(i): return tuple(map(float,data[i].split("(")[-1].split(")")[0].split(",")))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def move(o,z,t): return tuple(x+y*t for x,y in zip(o,z))
def cross(a,b):
    x,y,z = a
    u,v,w = b
    return y*w-z*v,z*u-x*w,x*v-y*u
def frame(i):
    assert kind(i) == "AXIS2_PLACEMENT_3D"
    p,z,x = map(vec,refs(i))
    assert max(abs(dot(x,z)),abs(dot(x,x)-1),abs(dot(z,z)-1)) < 1e-9
    return p,x,cross(z,x),z
def world(p,frames):
    for o,x,y,z in reversed(frames):
        p = move(move(move(o,x,p[0]),y,p[1]),z,p[2])
    return p

# Context relationships give the placements. The root's list of items is unused.
children, solids = defaultdict(list), {}
used = set()
for i,b in data.items():
    if kind(i) == "SHAPE_REPRESENTATION":
        ctx = refs(i)[-1]
        assert any("SI_UNIT ( .MILLI., .METRE. )" in data[j] for j in refs(ctx))
    if kind(i) == "SHAPE_REPRESENTATION_RELATIONSHIP":
        part,rep = refs(i)
        solid, = (s for s in refs(rep) if kind(s) == "MANIFOLD_SOLID_BREP")
        assert part not in solids
        solids[part] = solid
    if kind(i) == "CONTEXT_DEPENDENT_SHAPE_REPRESENTATION":
        rel,ds = refs(i)
        parent,part,t = refs(rel)
        a,c = refs(t)
        assert frame(c) == ((0,0,0),(1,0,0),(0,1,0),(0,0,1))
        usage, = refs(ds)
        assert usage not in used
        used.add(usage)
        children[parent].append((part,int(label(usage)[4:]),frame(a)))
assert used == {i for i in data if kind(i) == "NEXT_ASSEMBLY_USAGE_OCCURRENCE"}
assert set(solids.values()) == {i for i in data if kind(i) == "MANIFOLD_SOLID_BREP"}
root, = set(children)-{c for group in children.values() for c,_,_ in group}

@lru_cache(None)
def vertices(i):
    if kind(i) == "VERTEX_POINT": return {refs(i)[0]}
    # Bounds only. Exclude curve and surface construction references.
    stop = {"ADVANCED_FACE":-1,"EDGE_CURVE":2}.get(kind(i))
    return set().union(*(vertices(j) for j in refs(i)[:stop]))

@lru_cache(None)
def cylinders(s):
    shell, = refs(s)
    assert kind(shell) == "CLOSED_SHELL"
    result = []
    for f in refs(shell):
        surf = refs(f)[-1]
        if kind(surf) != "CYLINDRICAL_SURFACE": continue
        o,_,_,z = frame(refs(surf)[0])
        h = [dot(sub(vec(j),o),z) for j in vertices(f)]
        r = float(data[surf].split(",")[-1].split(")")[0])
        result.append((round(r,6),data[f].endswith(".T. )"),move(o,z,min(h)),move(o,z,max(h))))
    return result

parts, rows = {}, []
def visit(i,path=(),frames=()):
    if i in children:
        for j,n,t in children[i]: visit(j,path+(n,),frames+(t,))
        return
    assert path not in parts
    s = solids[i]
    parts[path] = label(i),s
    for r,out,u,w in cylinders(s):
        a,b = world(u,frames),world(w,frames)
        rows.append((path,r,out,a,b,round(math.dist(a,b),6)))
visit(root)
assert set(s for n,s in parts.values()) == set(solids.values())
def tag(p): return "/".join(map(str,p))
def desc(p): return parts[p][0]+"@"+tag(p)
def segment(a,b): return tuple(sorted(tuple(round(x,6) for x in p) for p in (a,b)))
def gap(segments):
    mid = [tuple((x+y)/2 for x,y in zip(a,b)) for a,b in segments]
    return round(min(math.dist(a,b) for a,b in itertools.combinations(mid,2)),5) if len(mid)>1 else None

# Identify candidates by dimensions before inspecting labels. Collapse split faces.
targets = {(1,8),(1.5,20),(1.5,30),(7.5,100),(7.5,225)}
groups = {k:defaultdict(list) for k in sorted(targets)}
for p,r,out,a,b,L in rows:
    if out and (r,L) in targets:
        groups[r,L][p].append((a,b))
def overlap(a,b,c,d):
    length = math.dist(a,b)
    axis = tuple(t/length for t in sub(b,a))
    h = [dot(sub(v,a),axis) for v in (c,d)]
    if any(math.dist(v,move(a,axis,t))>0.001 for v,t in zip((c,d),h)): return 0
    return round(max(0,min(length,max(h))-max(0,min(h))),5)

# Second measurement on each definition, using circular edges of planar faces.
def rings(s,r):
    ends = {}
    for f in refs(refs(s)[0]):
        if kind(refs(f)[-1]) != "PLANE": continue
        for bound in refs(f)[:-1]:
            for oe in refs(refs(bound)[0]):
                curve = refs(refs(oe)[0])[-1]
                assert kind(curve) == "CIRCLE"
                if abs(float(data[curve].split(",")[-1].split(")")[0])-r)<1e-6:
                    ends[f] = frame(refs(curve)[0])[0]
    a,b = ends.values()
    return dict(plane_faces=sorted(ends),span_mm=round(math.dist(a,b),6))

def summarize(r,L):
    hits = groups[r,L]
    segments, matches = set(), {}
    for p,faces in sorted(hits.items()):
        a,b = faces[0]
        key = segment(a,b)
        assert len(faces)==2 and segment(*faces[1])==key
        segments.add(key)
        # Require the companion head or inner wall on the same closed solid.
        R,H,side = {1:(1.9,2,True),1.5:(2.75,3,True),7.5:(6.5 if L==100 else 6,L,False)}[r]
        other = [(c,d) for q,t,out,c,d,h in rows if p==q and (t,h,out)==(R,H,side)]
        assert len(other)==2
        for c,d in other:
            if side:
                assert min(math.dist(x,y) for x in (a,b) for y in (c,d))<1e-6
                assert abs(max(math.dist(x,y) for x in (a,b) for y in (c,d))-L-H)<1e-6
            else: assert segment(c,d)==key
        # Coaxial inward cylindrical faces with positive axial overlap.
        radii = {1:{0.8,1.2},1.5:{1.25,1.3,1.7},7.5:{7.5}}[r]
        nearby = set()
        for q,t,out,c,d,h in rows:
            if p==q or out or t not in radii: continue
            shared = overlap(a,b,c,d)
            if shared>0.001: nearby.add(desc(q))
        matches[desc(p)] = sorted(nearby)
    caps = {str(s):rings(s,r) for s in {parts[p][1] for p in hits}}
    assert all(k["span_mm"]==L for k in caps.values())
    return dict(outer_faces=2*len(hits),end_check_by_solid=caps,
                placements=len(hits),distinct_segments=len(segments),min_midpoint_gap_mm=gap(segments),
                coaxial=matches)

# Independent reverse lookup from the four link bodies, including adjacent longer screws.
reverse = defaultdict(dict)
for p,r,out,a,b,L in rows:
    if parts[p][0].removeprefix("Mirror-") not in ("J3-J4","J6-J7") or out or r!=1.2: continue
    found = {(q,h) for q,t,side,c,d,h in rows if t==1 and side and overlap(a,b,c,d)>0.001}
    (q,h), = found
    reverse[desc(p)][segment(a,b)] = (L,h,tag(q))
# Measure all four controller bore axes and reverse search for coaxial shafts.
core = {}
for p,r,out,a,b,L in rows:
    if parts[p][0]!="CoreS3_RS485" or out: continue
    assert abs(a[0]-b[0])+abs(a[1]-b[1]) < 1e-6
    core[segment(a,b)] = sorted(set(desc(q) for q,t,side,c,d,h in rows
        if side and t in (1,1.5,2) and overlap(a,b,c,d)>0.001))
assert len(core)==4
pitch = [round(max(v)-min(v),5) for v in zip(*(a[:2] for a,b in core))]
counts = Counter()
midpoints = set()
for p,(n,s) in parts.items():
    if not re.fullmatch(r"M[234]-[0-9]+|1-4-20UNC",n): continue
    counts[n] += 1
    faces = [(r,a,b) for q,r,out,a,b,L in rows if q==p and out]
    assert len(faces)==4
    radius = min(r for r,a,b in faces)
    (a,b), = {segment(a,b) for r,a,b in faces if r==radius}
    midpoints.add(tuple(round((x+y)/2,6) for x,y in zip(a,b)))
summary = dict(screw_labels=counts,distinct_shaft_midpoints=len(midpoints),core_xy_span_mm=pitch,core_bore_matches=sorted(core.values()),closed_solids=len(solids),placed_solids=len(parts),cylinder_faces=len(rows),
               by_outer_diameter_and_span_mm={f"{2*r:g}x{L}":summarize(r,L) for r,L in groups},
               link_bores_2_4_mm={k:sorted(v.values()) for k,v in sorted(reverse.items())})
print(json.dumps(summary,sort_keys=True,ensure_ascii=False,indent=2))
