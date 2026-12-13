"""Recursive XY-cut reading order for one page's regions (children stay under their parent)."""
def _groups(units, lo, hi, tol):
    us = sorted(units, key=lambda u: u[lo])
    groups=[[us[0]]]; end=us[0][hi]
    for u in us[1:]:
        if u[lo] >= end - tol: groups.append([u])
        else: groups[-1].append(u)
        end=max(end,u[hi]) if len(groups[-1])>1 else u[hi]
    return groups

def _cut(units, tol=1.0):
    if len(units) <= 1: return list(units)
    g = _groups(units, "t", "b", tol)
    if len(g) > 1: return [u for grp in g for u in _cut(grp)]
    g = _groups(units, "l", "r", tol)
    if len(g) > 1: return [u for grp in g for u in _cut(grp)]
    return sorted(units, key=lambda u: (u["t"], u["l"]))

def xy_order(regions):
    """regions: dicts with region_id,l,t,r,b,parent_id. Returns region_ids in reading order."""
    ids = {r["region_id"] for r in regions}
    kids = {}
    for r in regions:
        p = r.get("parent_id")
        if p in ids: kids.setdefault(p, []).append(r)
    out = []
    def emit(r):
        out.append(r["region_id"])
        for c in _cut(kids.get(r["region_id"], [])): emit(c)
    top = [r for r in regions if r.get("parent_id") not in ids]
    for r in _cut(top): emit(r)
    return out
