"""08_figures.py - draws Figures 1-3 and S1-S2 from the result files with plain matplotlib.

Usage: python 08_figures.py <study_folder> [<output_folder>]
Default output: <study_folder>/04_results/figures/  (PNG, 400 dpi, page width 7.2 in)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator

S = Path(sys.argv[1])
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else S / "04_results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
P, R = S / "02_data_processed", S / "04_results"
INK, ACC, GREY = "#1F4E79", "#B5501C", "#6B6B6B"
plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "axes.titleweight": "normal", "axes.titlelocation": "left",
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 8, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "xtick.direction": "out", "ytick.direction": "out",
    "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42, "ps.fonttype": 42,
})


def letter(ax, s, dx=-0.18, dy=1.02):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom", ha="right")


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return p, c - h, c + h


def fig1():
    Q = pd.read_csv(P / "questions_master.csv"); ST = pd.read_csv(P / "stories_master.csv")
    el = Q.groupby("attribute1")["implicit"].agg(["sum", "count"]).reset_index()
    el[["p", "lo", "hi"]] = el.apply(lambda r: pd.Series(wilson(r["sum"], r["count"])), axis=1)
    el = el.sort_values("p").reset_index(drop=True)
    ls = Q.groupby("local_or_sum")["implicit"].agg(["sum", "count"]).reindex(["local", "summary"]).reset_index()
    ls[["p", "lo", "hi"]] = ls.apply(lambda r: pd.Series(wilson(r["sum"], r["count"])), axis=1)
    fig = plt.figure(figsize=(6.75, 3.0))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.3, 0.85, 1.15], wspace=0.62)
    a1, a2, a3 = [fig.add_subplot(gs[0, i]) for i in range(3)]
    y = np.arange(len(el))
    a1.hlines(y, el.lo * 100, el.hi * 100, color=INK, lw=1.2); a1.plot(el.p * 100, y, "o", color=INK, ms=4.5)
    a1.set_yticks(y); a1.set_yticklabels([f"{a.capitalize()} ({n:,})" for a, n in zip(el.attribute1, el["count"])])
    a1.axvline(Q.implicit.mean() * 100, color=GREY, lw=0.8, ls=(0, (3, 2)), zorder=0)
    a1.text(Q.implicit.mean() * 100 + 1.2, -0.45, "all questions", color=GREY, fontsize=7, va="center")
    a1.set_xlim(-3, 66); a1.set_ylim(-0.8, len(el) - 0.4); a1.set_xlabel("Labeled implicit (%)")
    a1.set_title("Implicit share differs\nby narrative element")
    x = np.arange(2)
    a2.vlines(x, ls.lo * 100, ls.hi * 100, color=INK, lw=1.2); a2.plot(x, ls.p * 100, "o", color=INK, ms=4.5)
    a2.set_xticks(x); a2.set_xticklabels([f"Local\n({ls['count'][0]:,})", f"Summary\n({ls['count'][1]:,})"])
    a2.set_xlim(-0.6, 1.6); a2.set_ylim(0, 70); a2.set_ylabel("Labeled implicit (%)")
    a2.set_title("Summary items are\nmore often implicit")
    a3.hist(ST.prop_implicit * 100, bins=np.arange(0, 60, 4), color="#9DB4CC", edgecolor="white", lw=0.6)
    m = ST.prop_implicit.mean() * 100
    a3.axvline(m, color=INK, lw=1.2); a3.text(m + 1.2, a3.get_ylim()[1] * 0.93, f"mean {m:.1f}%", color=INK, fontsize=7)
    a3.set_xlabel("Implicit questions in story (%)"); a3.set_ylabel("Stories"); a3.set_title("Stories differ in\nimplicit share")
    for a, l in zip((a1, a2, a3), "ABC"): letter(a, l)
    fig.savefig(OUT / "Figure1_descriptives.png"); plt.close(fig)


def logx(ax, lo, hi, ticks):
    ax.set_xscale("log"); ax.set_xlim(lo, hi)
    ax.xaxis.set_major_locator(FixedLocator(ticks)); ax.xaxis.set_major_formatter(FixedFormatter([f"{t:g}" for t in ticks]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.axvspan(0.90, 1 / 0.90, color="#E6E6E6", zorder=0, lw=0); ax.axvline(1, color=GREY, lw=0.8, zorder=1)


def fig2():
    fx = pd.read_csv(R / "models/fixed_effects_all_models.csv")
    sn = pd.read_csv(R / "sensitivity/sensitivity_within_story_slopes.csv")
    fig = plt.figure(figsize=(5.95, 6.2))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.8, 1.55], hspace=0.62, wspace=0.1)
    aA = fig.add_subplot(gs[0, :])
    rows = [("Referential overlap", "A1_referential", "ref", INK), ("Semantic similarity (LSA)", "A2_semantic", "sem", INK),
            ("Causal cohesion", "A3_causal", "cau", ACC), ("Causal cohesion, causal questions", "A6_causal_questions_H3b", "cau", ACC)]
    for i, (lab, mod, d, c) in enumerate(rows):
        y = len(rows) - 1 - i
        for term, off, mk in [(f"{d}_w", 0.14, "o"), (f"{d}_b", -0.14, "s")]:
            r = fx[(fx.model == mod) & (fx.term == term)].iloc[0]; cc = c if term.endswith("_w") else GREY
            aA.plot([r.OR_lo, r.OR_hi], [y + off] * 2, color=cc, lw=1.2)
            aA.plot(r.OR, y + off, mk, ms=5, mfc=cc if term.endswith("_w") else "white", mec=cc, mew=1.1)
    aA.set_yticks(range(len(rows))); aA.set_yticklabels([r[0] for r in rows][::-1])
    logx(aA, 0.62, 1.3, (0.7, 0.8, 0.9, 1.0, 1.1, 1.25)); aA.set_ylim(-0.6, len(rows) - 0.4)
    aA.set_xlabel("Odds ratio of an implicit label per SD (log scale)")
    aA.set_title("Only causal cohesion shows a clear within-story association")
    aA.legend(handles=[Line2D([], [], marker="o", color=GREY, mfc=GREY, ls="none", ms=5, label="within story"),
                       Line2D([], [], marker="s", color=GREY, mfc="white", ls="none", ms=5, label="between stories"),
                       Patch(color="#E6E6E6", label="equivalence region")], loc="lower left", fontsize=7)
    order = ["0 ", "1 ", "2 ", "3 ", "4 ", "5 ", "7 ", "8 ", "10 "]
    short = ["Main analysis", "Element removed", "Agreed labels", "No duplicates", "Local/summary labels", "FKGL components",
             "Collection effect", "Sections ≥ 50 words", "Word2vec added"]
    dims = [("referential", "Referential", INK), ("semantic (LSA)", "Semantic (LSA)", INK), ("causal connectives", "Causal cohesion", ACC)]
    axs = [fig.add_subplot(gs[1, j]) for j in range(3)]
    for j, (ax, (d, title, c)) in enumerate(zip(axs, dims)):
        for i, v in enumerate(order):
            y = len(order) - 1 - i; s = sn[sn.variant.str.startswith(v) & (sn.dimension == d)]
            if s.empty:
                ax.text(1.0, y, "n.a.", fontsize=7, color=GREY, ha="center", va="center"); continue
            r = s.iloc[0]; main = v == "0 "
            ax.plot([r.OR_lo, r.OR_hi], [y, y], color=c, lw=1.6 if main else 1.0)
            ax.plot(r.OR, y, "D" if main else "o", ms=5 if main else 4, color=c)
        logx(ax, 0.66, 1.3, (0.7, 0.9, 1.1)); ax.set_ylim(-0.6, len(order) - 0.4); ax.set_title(title)
        ax.set_yticks(range(len(order)))
        if j == 0:
            n = [int(sn[sn.variant.str.startswith(v)].n_questions.iloc[0]) for v in order]
            ax.set_yticklabels([lab + ("" if k == 9601 else f" ({k:,})") for lab, k in zip(short, n)][::-1])
        else:
            ax.set_yticklabels([]); ax.tick_params(axis="y", length=0)
    axs[1].set_xlabel("Within-story odds ratio per SD (log scale)")
    letter(aA, "A", -0.4, 1.04); letter(axs[0], "B", -1.3, 1.1); letter(axs[1], "C", -0.04, 1.1); letter(axs[2], "D", -0.04, 1.1)
    fig.savefig(OUT / "Figure2_forest_sensitivity.png"); plt.close(fig)


def fig3():
    pr = pd.read_csv(R / "models/predicted_probabilities.csv")
    cf = pd.read_csv(R / "models/confirmatory_within_story_slopes.csv"); h3 = pd.read_csv(R / "models/H3b_causal_questions.csv")
    dims = ["Referential overlap", "Semantic similarity (LSA)", "Causal connectives", "Causal connectives: causal-relationship questions"]
    titles = ["Referential overlap\nall elements", "Semantic (LSA)\nall elements", "Causal cohesion\nall elements", "Causal cohesion\ncausal-relationship items"]
    ors = [cf.iloc[0], cf.iloc[1], cf.iloc[2], h3.iloc[0]]
    fig = plt.figure(figsize=(7.4, 2.95))
    gs = fig.add_gridspec(1, 5, width_ratios=[1, 1, 1, 0.18, 1], wspace=0.42)
    axes = [fig.add_subplot(gs[0, 0])]; axes += [fig.add_subplot(gs[0, i], sharey=axes[0]) for i in (1, 2)]; axes += [fig.add_subplot(gs[0, 4])]
    for k, (ax, d) in enumerate(zip(axes, dims)):
        s = pr[pr.dimension == d]; c = ACC if k >= 2 else INK
        ax.fill_between(s.x, s.lo * 100, s.hi * 100, color=c, alpha=0.18, lw=0); ax.plot(s.x, s.p * 100, color=c, lw=1.6)
        r = ors[k]; pt = "p < .001" if r.p < .001 else f"p = {r.p:.3f}".replace("0.", ".")
        ax.text(0.04, 0.04, f"OR {r.OR:.2f} [{r.OR_lo:.2f}, {r.OR_hi:.2f}]\n{pt}", transform=ax.transAxes, fontsize=7, color="#333333")
        ax.set_title(titles[k])
        if k in (1, 2): plt.setp(ax.get_yticklabels(), visible=False)
    p3, p4 = pr[pr.dimension.isin(dims[:3])], pr[pr.dimension == dims[3]]
    axes[0].set_ylim(np.floor(p3.lo.min() * 100) - 3.5, np.ceil(p3.hi.max() * 100) + 0.5)
    axes[3].set_ylim(np.floor(p4.lo.min() * 100) - 6, np.ceil(p4.hi.max() * 100) + 1)
    axes[0].set_ylabel("Predicted implicit (%)")
    fig.supxlabel("Section cohesion relative to its story's mean (within-story SD)", fontsize=9, y=-0.05)
    fig.suptitle("Within stories, only causal cohesion predicts fewer implicit questions", fontsize=9, x=0.07, ha="left", y=1.1)
    for a, l in zip(axes, "ABCD"): letter(a, l, -0.14, 1.04)
    fig.savefig(OUT / "Figure3_predicted_probabilities.png"); plt.close(fig)


def figS1():
    pw = pd.read_csv(R / "power/power_within_story_slope.csv")
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    ax.errorbar(pw.OR, pw.power, yerr=1.96 * pw.mc_se, fmt="o-", color=INK, ms=4, lw=1.2)
    ax.axhline(0.8, color=GREY, lw=0.8, ls=(0, (3, 2))); ax.text(0.959, 0.83, "80% power", color=GREY, fontsize=7, ha="right")
    ax.set_xlabel("True within-story odds ratio per SD"); ax.set_ylabel("Power (α = .05/3)"); ax.set_ylim(-0.05, 1.08)
    ax.set_title("Effects of OR ≤ 0.90 are detected\nwith at least 80% power")
    fig.savefig(OUT / "FigureS1_power.png"); plt.close(fig)


def figS2():
    d = pd.read_csv(R / "models/dharma_scaled_residuals_full_model.csv")
    dg = pd.read_csv(R / "models/residual_diagnostics.csv").iloc[0]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(7.2, 2.5), gridspec_kw=dict(wspace=0.5))
    u = np.sort(d.scaled.values); e = (np.arange(1, len(u) + 1) - 0.5) / len(u)
    a1.plot([0, 1], [0, 1], color=GREY, lw=0.8); a1.plot(e, u, color=INK, lw=1.2)
    a1.set_xlabel("Expected (uniform)"); a1.set_ylabel("Observed scaled residual"); a1.set_title("Residuals follow\nthe uniform line")
    a1.text(0.04, 0.9, f"KS D = {dg.dharma_uniformity_D:.3f}\np = {dg.dharma_uniformity_p:.2f}".replace("0.", "."), transform=a1.transAxes, fontsize=7, va="top")
    for ax, col, title, xl in [(a2, "fitted_pop", "No trend with the\npredicted probability", "Predicted probability"),
                               (a3, "cau_w", "No trend with within-story\ncausal cohesion", "Causal cohesion (SD)")]:
        q = pd.qcut(d[col], 20, duplicates="drop"); g = d.groupby(q, observed=True).scaled
        ax.axhline(0.5, color=GREY, lw=0.8)
        ax.errorbar(d.groupby(q, observed=True)[col].mean(), g.mean(), yerr=1.96 * g.std() / np.sqrt(g.size()), fmt="o", ms=3.5, color=INK, lw=1)
        ax.set_ylim(0.42, 0.58); ax.set_xlabel(xl); ax.set_title(title)
    a2.set_ylabel("Mean scaled residual")
    for a, l in zip((a1, a2, a3), "ABC"): letter(a, l)
    fig.savefig(OUT / "FigureS2_residual_diagnostics.png"); plt.close(fig)


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, figS1, figS2):
        f(); print("drew", f.__name__)
