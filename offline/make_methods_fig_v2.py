#!/usr/bin/env python
"""Diagram of the offline search flow for the methods report -> out/offline/report/methods/search_flow_v2.png (phase-2 rebuild, hierarchical section step)"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "offline", "report", "methods", "search_flow_v2.png")
INK, MUTED, BLUE, GREEN, RED, GREY = "#1f2328", "#59636e", "#2f6fdd", "#1a7f37", "#cf222e", "#eef1f4"

fig, ax = plt.subplots(figsize=(10, 6.2), dpi=200)
ax.set_xlim(0, 100); ax.set_ylim(0, 64); ax.axis("off")


def box(x, y, w, h, title, body, edge=BLUE, fill="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", lw=1.4, ec=edge, fc=fill))
    ax.text(x + 1.2, y + h - 1.6, title, fontsize=9.5, weight="bold", color=INK, va="top")
    ax.text(x + 1.2, y + h - 5.0, body, fontsize=7.6, color=MUTED, va="top", linespacing=1.35)


def arrow(x1, y1, x2, y2, label=None, color=INK, lx=0, ly=0):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.2, color=color))
    if label:
        ax.text((x1 + x2) / 2 + lx, (y1 + y2) / 2 + ly, label, fontsize=7.3, color=color, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.6))


box(2, 50, 31, 12, "Query (en / km / lo / vi)", "embedded twice: base BGE-M3 and\nBGE-M3 fine-tuned on the bank (ft-all);\nsearches only its own language's bank", fill=GREY)
box(38, 50, 27, 12, "0  Off-topic gate", "ft-all section score  OR  classifier\n(logistic regression on ft-all vector);\nthreshold: 2% of in-bank questions", edge=RED)
box(73, 50, 25, 12, "Not covered", "\"This guideline does not cover\nyour question\" + section list", edge=RED, fill="#fff5f5")
box(2, 30, 42, 17, "1  Section (base BGE-M3)",
    "51 sections (5.4k items, 17k wordings, 1,022 chunks):\n  best item score in the section\n"
    "  + λ · best cosine to one of its chunks\n"
    "weights tuned for \"true section among 3\"\n(not for the final answer); the user picks\none of the 3 section titles")
box(50, 30, 48, 17, "2  Rank inside the section (ft-all + reranker)",
    "item score S = max over its stored wordings of\n   [cos(q, wording) + w · char-n-gram sim]\n"
    "   + β · cos(q, answer) + γ · cos(q, source chunk)\n"
    "top 5 → cross-encoder (bge-reranker-v2-m3) reads\n   query + (question + answer):  S += ρ · sigmoid\n"
    "keep the 3 best with DIFFERENT answers")
box(2, 4, 44, 19, "3  Shown to the health worker",
    "3 stored questions (never a direct answer)\n+ \"None of these\"\n\nthe answer, its citation (printed page) and the\nguideline excerpt in the user's language appear\nonly after a question is picked", edge=GREEN, fill="#f3fbf5")
box(54, 4, 44, 19, "\"None of these\"",
    "the section's full guideline page in the\nuser's language, marked \"not covered in the\nquestion bank\"", edge=MUTED, fill=GREY)

arrow(33.4, 56, 37.6, 56)
arrow(65.4, 56, 72.6, 56, "out of\nscope", RED, ly=-3.6)
arrow(51.5, 49.6, 23, 47.4, "in scope", ly=-1.4, lx=2)
arrow(44, 38.5, 50, 38.5, "picked")
arrow(74, 30, 30, 23.4)
arrow(46, 9, 54, 9, "none fits")
fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print(OUT)
