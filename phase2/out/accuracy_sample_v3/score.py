#!/usr/bin/env python
"""Score the filled review sheet.

    python out/accuracy_sample/score.py [review.csv]       (any python 3; standard library only)

Reads review.csv (default: the one next to this script) and sample.json (population sizes per stratum). A row counts
as reviewed when `verdict` is filled. Prints, overall and per stratum: n reviewed, n right, error rate and its 95%
Wilson interval; the same split by severity, by error_type and by flagged_before; and how many of the errors the
automatic pre-check (auto_flags) caught. No rate is printed for a group with fewer than MIN_N reviewed rows.
Stops with an error if a filled row has a value outside the allowed lists (see README.md).
"""
import collections, csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_N = 10
Z = 1.959964
VERDICTS = {"right", "wrong"}
SEVERITIES = ["critical", "major", "minor"]
ERROR_TYPES = ["wrong_cell", "wrong_column", "changed_word", "changed_number", "missing_row", "missing_header",
               "not_linked_continuation", "duplicate", "order", "caption", "heading_split", "other"]
STRATA = ["table", "body_text", "flowchart", "figure", "image"]


def wilson(k, n):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def rate(k, n):
    """'k/n = x% [lo-hi]' or a refusal when n < MIN_N."""
    if n < MIN_N:
        return f"{k}/{n}: no rate (fewer than {MIN_N} reviewed)"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.1f}%  [95% Wilson {100 * lo:.1f}-{100 * hi:.1f}%]"


def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    bad = []
    for i, r in enumerate(rows, start=2):
        v = (r.get("verdict") or "").strip().lower()
        r["verdict"] = v
        r["severity"] = (r.get("severity") or "").strip().lower()
        r["types"] = [t.strip().lower() for t in (r.get("error_type") or "").replace(",", ";").split(";") if t.strip()]
        if not v:
            continue
        if v not in VERDICTS:
            bad.append(f"line {i} {r['chunk_id']}: verdict '{v}' (allowed: right / wrong)")
        if v == "wrong":
            if r["severity"] not in SEVERITIES:
                bad.append(f"line {i} {r['chunk_id']}: wrong needs severity critical / major / minor, got '{r['severity']}'")
            if not r["types"]:
                bad.append(f"line {i} {r['chunk_id']}: wrong needs an error_type")
            bad += [f"line {i} {r['chunk_id']}: unknown error_type '{t}'" for t in r["types"] if t not in ERROR_TYPES]
        elif r["severity"] or r["types"]:
            bad.append(f"line {i} {r['chunk_id']}: verdict right but severity / error_type filled")
        if r["stratum"] not in STRATA:
            bad.append(f"line {i} {r['chunk_id']}: unknown stratum '{r['stratum']}'")
    if bad:
        sys.exit("review.csv has invalid values, nothing scored:\n  " + "\n  ".join(bad))
    return rows


def block(title, groups, rev):
    """groups: [(label, rows)] -> error rate per group."""
    print(f"\n## {title}")
    for label, rs in groups:
        rr = [r for r in rs if r["verdict"]]
        k = sum(r["verdict"] == "wrong" for r in rr)
        print(f"  {label:28s} reviewed {len(rr):3d} of {len(rs):3d}, right {len(rr) - k:3d}, error rate {rate(k, len(rr))}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "review.csv")
    rows = load(path)
    rev = [r for r in rows if r["verdict"]]
    pop = json.load(open(os.path.join(HERE, "sample.json")))["population_sizes"]
    print(f"# Accuracy sample score: {path}")
    print(f"rows {len(rows)}, reviewed {len(rev)}, not yet reviewed {len(rows) - len(rev)}")
    if not rev:
        print("nothing reviewed yet: no rates")
        return
    reviewers = collections.Counter(r.get("reviewer", "").strip() or "(blank)" for r in rev)
    print("reviewers:", dict(reviewers))

    by_s = [(s, [r for r in rows if r["stratum"] == s]) for s in STRATA]
    block("Error rate (wrong / reviewed), overall and per stratum", [("ALL (unweighted sample)", rows)] + by_s, rev)

    # stratified estimate for the whole chunk set: weights = population share of each stratum
    ok = [(s, rs) for s, rs in by_s if sum(1 for r in rs if r["verdict"]) >= MIN_N]
    if len(ok) == len(STRATA):
        N = sum(pop[s] for s in STRATA)
        est, var = 0.0, 0.0
        for s, rs in by_s:
            rr = [r for r in rs if r["verdict"]]
            n, k = len(rr), sum(r["verdict"] == "wrong" for r in rr)
            w, p = pop[s] / N, k / n
            fpc = (pop[s] - n) / (pop[s] - 1) if pop[s] > 1 else 0.0
            est += w * p
            var += w * w * p * (1 - p) / max(1, n - 1) * fpc
        se = math.sqrt(var)
        print(f"  {'ALL (weighted to the chunk set)':28s} {100 * est:.1f}%  [95% normal approx. {100 * max(0, est - Z * se):.1f}-"
              f"{100 * min(1, est + Z * se):.1f}%]  (stratum weights = population share; strata sampled unequally)")
    else:
        print(f"  ALL (weighted to the chunk set): no estimate until every stratum has >= {MIN_N} reviewed rows")

    print("\n## By severity (share of reviewed rows with that severity)")
    for label, rs in [("ALL", rows)] + by_s:
        rr = [r for r in rs if r["verdict"]]
        print(f"  {label}:")
        for sev in SEVERITIES:
            print(f"    {sev:10s} {rate(sum(r['severity'] == sev for r in rr), len(rr))}")

    print("\n## By error_type (share of reviewed rows with that type; a row can have several types)")
    for label, rs in [("ALL", rows)] + by_s:
        rr = [r for r in rs if r["verdict"]]
        c = collections.Counter(t for r in rr for t in r["types"])
        print(f"  {label}:" + ("" if c else " no errors recorded"))
        for t in ERROR_TYPES:
            if c[t]:
                print(f"    {t:24s} {rate(c[t], len(rr))}")

    block("By flagged_before (flagged by an earlier fault list), overall",
          [(f"flagged_before={v}", [r for r in rows if r["flagged_before"] == v]) for v in ("yes", "no")], rev)
    for s, rs in by_s:
        block(f"By flagged_before, stratum {s}",
              [(f"flagged_before={v}", [r for r in rs if r["flagged_before"] == v]) for v in ("yes", "no")], rev)

    print("\n## Automatic pre-check vs verdict (only rows the pre-check ran on: table / body_text with a text layer)")
    for label, rs in [("ALL", rows)] + by_s:
        chk = [r for r in rs if r["verdict"] and not r["auto_flags"].startswith("not checked")]
        if not chk:
            continue
        wrong = [r for r in chk if r["verdict"] == "wrong"]
        caught = [r for r in wrong if r["auto_flags"] != "none"]
        flagged = [r for r in chk if r["auto_flags"] != "none"]
        print(f"  {label}: errors caught by auto_flags {rate(len(caught), len(wrong))}")
        print(f"  {'':{len(label)}}  flagged rows that are wrong  {rate(sum(r['verdict'] == 'wrong' for r in flagged), len(flagged))}")
        for sev in SEVERITIES:
            ws = [r for r in wrong if r["severity"] == sev]
            if ws:
                print(f"  {'':{len(label)}}  {sev} errors caught {rate(sum(r['auto_flags'] != 'none' for r in ws), len(ws))}")


if __name__ == "__main__":
    main()
