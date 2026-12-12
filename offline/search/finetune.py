#!/usr/bin/env python
"""Fine-tune BGE-M3 on the bank (ft-all), the model that ranks items inside a section.

Training triplets: anchor and positive are two wordings of the same item, in any of the 4 languages (so cross-lingual
pairs too); the hard negative is a wording of an item in the SAME section with a DIFFERENT answer, the siblings that
cause most misses. Contrastive loss over the positives and hard negatives of the batch (scale 20), batch 64, lr 1e-5,
1 epoch, max 96 tokens. Held-out test wordings and new items are never trained on.

The base model still picks the sections: ft-all alone lost the section of new questions (km 88% vs 96% in the top 3).

    <emb python> -m offline.search.finetune         (GPU)  -> out/offline/search/model.ft-all
"""
import argparse, os, random

import numpy as np

from offline.common import ALL_LANGS, QA, SEARCH, encode, load_embedder, log, read_json, read_jsonl
from offline.search.searcher import ANS_EQ, item_strings


def held_out(r, it):
    """The item's held-out test paraphrase in every language."""
    if it["hold"] is None:
        return {}
    return {l: ps[it["hold"]] for l, ps in r["paraphrases"].items() if len(ps) > it["hold"]}


def triplets(items, qa, base, per_item=8, seed=0, only_odd=False):
    rnd = random.Random(seed)
    train = sorted(q for q, it in items.items() if it["pool"] and (not only_odd or it["section"] % 2 == 1))
    strings = {q: {l: item_strings(qa[q], l, skip=(held_out(qa[q], items[q]).get(l),)) for l in ALL_LANGS} for q in train}
    eqv = np.load(os.path.join(SEARCH, "answers_en.npy"))
    eqi = {q: i for i, q in enumerate(read_json(os.path.join(SEARCH, "answers_en.json")))}
    qv = encode(base, [qa[q]["question"]["en"] for q in train])
    ans = eqv[[eqi[q] for q in train]]
    sec = np.array([items[q]["section"] for q in train])
    hard = {}
    for i, q in enumerate(train):
        same = np.where(sec == sec[i])[0]
        hard[q] = [train[j] for j in same[np.argsort(-(qv[same] @ qv[i]))]
                   if j != i and float(ans[j] @ ans[i]) < ANS_EQ][:3]
    out = []
    for q in train:
        pool = [(l, t) for l in ALL_LANGS for t in strings[q][l]]
        if len(pool) < 2:
            continue
        for _ in range(per_item):
            (_, a), (lp, p) = rnd.sample(pool, 2)
            n = None
            if hard[q]:
                hs = strings.get(rnd.choice(hard[q]), {}).get(lp)          # negative in the positive's language
                n = rnd.choice(hs) if hs else None
            out.append((a, p, n))
    rnd.shuffle(out)
    return [t for t in out if t[2]]


def train(base, trip, out_dir, bs=64, lr=1e-5, scale=20.0):
    import torch
    import torch.nn.functional as F
    model = base[0].auto_model
    base.max_seq_length = 96
    steps = len(trip) // bs
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / (0.1 * steps)) * max(0.0, 1 - s / steps))
    base.train()

    def emb(texts):
        f = {k: v.to("cuda") if hasattr(v, "to") else v for k, v in base.tokenize(texts).items()}
        with torch.autocast("cuda", dtype=torch.bfloat16):
            e = base(f)["sentence_embedding"]
        return F.normalize(e.float(), dim=-1)
    log(f"train: {len(trip)} triplets, {steps} steps")
    for s in range(steps):
        b = trip[s * bs:(s + 1) * bs]
        a, p, n = (emb([x[k] for x in b]) for k in range(3))
        loss = F.cross_entropy(scale * a @ torch.cat([p, n]).T, torch.arange(len(b), device="cuda"))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad()
        if s % 100 == 0:
            log(f"step {s}/{steps} loss {loss.item():.3f}")
    base.eval()
    base.save(out_dir)
    log(f"saved {out_dir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only-odd", action="store_true", help="train on odd sections only (ft-odd, extra experiment)")
    a = ap.parse_args()
    out = os.path.join(SEARCH, "model.ft-odd" if a.only_odd else "model.ft-all")
    if os.path.exists(out):
        return log(f"{out} exists (delete it to retrain)")
    items = read_json(os.path.join(SEARCH, "split.json"))["items"]
    qa = {r["qa_id"]: r for r in read_jsonl(QA)}
    base = load_embedder()
    train(base, triplets(items, qa, base, only_odd=a.only_odd), out)


if __name__ == "__main__":
    main()
