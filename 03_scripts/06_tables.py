"""06_tables.py - builds the manuscript and supplement tables from the result files.

Usage: python 06_tables.py <study_folder>
Output: 04_results/tables/*.csv and tables_manuscript.md (pipe tables used by the manuscript builder).
"""
import sys
from pathlib import Path
import pandas as pd

S = Path(sys.argv[1])
R = S / "04_results"
OUT = R / "tables"
OUT.mkdir(parents=True, exist_ok=True)


def p_apa(p):
    return "< .001" if p < .001 else f"{p:.3f}".lstrip("0")


def ci(o, lo, hi):
    return f"{o:.2f} [{lo:.2f}, {hi:.2f}]"


md = []

# ---------------------------------------------------------------- Table 1: predictors
d = pd.read_csv(R / "descriptives/cohesion_predictors_sampleA_sections.csv")
names = {"Content-word overlap, adjacent sentences": "Content-word overlap (adjacent_overlap_cw_sent)",
         "Argument overlap, adjacent sentences": "Argument overlap (adjacent_overlap_argument_sent)",
         "Referential composite (z)": "Referential composite (mean of z scores)",
         "LSA similarity, all adjacent sentences": "LSA similarity (lsa_1_all_sent)",
         "Causal connectives (per word)": "Causal-list items per word (all_causal)",
         "FKGL": "Flesch-Kincaid Grade Level", "Section length (words)": "Section length (words)"}
t1 = pd.DataFrame({
    "Measure": d.measure.map(names),
    "*M*": d["mean"].map(lambda v: f"{v:.3f}" if abs(v) < 1 else f"{v:.1f}"),
    "*SD*": d["sd"].map(lambda v: f"{v:.3f}" if v < 1 else f"{v:.1f}"),
    "Range": [f"{a:.2f} to {b:.2f}" if b < 50 else f"{a:.0f} to {b:.0f}" for a, b in zip(d["min"], d["max"])],
    "Between stories (%)": (d.share_between_story * 100).map(lambda v: f"{v:.1f}"),
    "*r* with FKGL": d.r_fkgl.map(lambda v: "-" if abs(v - 1) < 1e-9 else f"{v:.2f}".replace("0.", ".")),
})
t1.to_csv(OUT / "Table1_predictors.csv", index=False)
md += ["TABLE1", "| " + " | ".join(t1.columns) + " |", "|" + "---|" * len(t1.columns)]
md += ["| " + " | ".join(map(str, r)) + " |" for r in t1.values]

# ---------------------------------------------------------------- Table 2: confirmatory
c = pd.read_csv(R / "models/confirmatory_within_story_slopes.csv")
h = pd.read_csv(R / "models/H3b_causal_questions.csv")
lab = {"referential": "Referential overlap", "semantic (LSA)": "Semantic similarity (LSA)",
       "causal connectives": "Causal cohesion"}
rows = []
for _, r in c.iterrows():
    rows.append([lab[r.model], ci(r.OR, r.OR_lo, r.OR_hi), p_apa(r.p), p_apa(r.p_holm), f"{r.AME_pp_per_SD:.2f}",
                 f"[{r.OR_lo90:.2f}, {r.OR_hi90:.2f}]", p_apa(r.p_equivalence_0_90) if "p_equivalence_0_90" in r else p_apa(r["p_equivalence_0.90"])])
r = h.iloc[0]
rows.append(["Causal cohesion, causal-relationship questions (H3b)", ci(r.OR, r.OR_lo, r.OR_hi), p_apa(r.p), "-",
             f"{r.AME_pp_per_SD:.2f}", "-", p_apa(r["p_equivalence_0.90"])])
t2 = pd.DataFrame(rows, columns=["Within-story slope", "OR [95% CI]", "*p*", "*p*~Holm~", "AME (pp)", "90% CI", "*p*~equiv~"])
t2.to_csv(OUT / "Table2_confirmatory.csv", index=False)
md += ["", "TABLE2", "| " + " | ".join(t2.columns) + " |", "|" + "---|" * len(t2.columns)]
md += ["| " + " | ".join(map(str, x)) + " |" for x in t2.values]

# ---------------------------------------------------------------- Table 3: full Model A and Model C
fx = pd.read_csv(R / "models/fixed_effects_all_models.csv")
termlab = {"elementcausal relationship": "Element: causal relationship", "elementcharacter": "Element: character",
           "elementfeeling": "Element: feeling", "elementoutcome resolution": "Element: outcome resolution",
           "elementprediction": "Element: prediction", "elementsetting": "Element: setting",
           "fkgl_z": "FKGL", "logw_z": "Log length", "fkgl_s": "FKGL", "logw_s": "Log length",
           "ref_w": "Referential overlap, within story", "ref_b": "Referential overlap, between stories",
           "sem_w": "Semantic similarity, within story", "sem_b": "Semantic similarity, between stories",
           "cau_w": "Causal cohesion, within story", "cau_b": "Causal cohesion, between stories",
           "ref_m": "Referential overlap, story mean", "sem_m": "Semantic similarity, story mean",
           "cau_m": "Causal cohesion, story mean", "global_z": "Global cohesion"}
a5 = fx[(fx.model == "A5_full") & (fx.term != "(Intercept)")]
mc = fx[(fx.model == "C_story_betabinomial") & (fx.term != "(Intercept)")]
rows = [[termlab[t.term], ci(t.OR, t.OR_lo, t.OR_hi), p_apa(t.p)] for t in a5.itertuples()]
rows += [["**Model C (stories)**", "", ""]]
rows += [[termlab[t.term], ci(t.OR, t.OR_lo, t.OR_hi), p_apa(t.p)] for t in mc.itertuples()]
t3 = pd.DataFrame(rows, columns=["Predictor", "OR [95% CI]", "*p*"])
t3.to_csv(OUT / "Table3_full_model_and_story_model.csv", index=False)
md += ["", "TABLE3", "| " + " | ".join(t3.columns) + " |", "|" + "---|" * len(t3.columns)]
md += ["| **Model A (questions)** | | |"]
md += ["| " + " | ".join(map(str, x)) + " |" for x in t3.values]

# ---------------------------------------------------------------- Table S1: sensitivity
s = pd.read_csv(R / "sensitivity/sensitivity_within_story_slopes.csv")
s["cell"] = [f"{ci(a, b, c_)}<br>*p* = {p_apa(p)}" if p >= .001 else f"{ci(a, b, c_)}<br>*p* < .001" for a, b, c_, p in zip(s.OR, s.OR_lo, s.OR_hi, s.p)]
s["cell"] = s["cell"].str.replace("*p* = < .001", "*p* < .001", regex=False)
w = s.pivot_table(index=["variant", "n_questions", "n_stories"], columns="dimension", values="cell", aggfunc="first").reset_index()
w = w[["variant", "n_questions", "n_stories", "referential", "semantic (LSA)", "causal connectives"]].fillna("-")
w = w.assign(_k=w.variant.str.extract(r"^(\d+)")[0].astype(int)).sort_values("_k").drop(columns="_k")
w["variant"] = w.variant.str.replace(r"^\d+ ", "", regex=True)
w.columns = ["Analysis", "Questions", "Stories", "Referential", "Semantic (LSA)", "Causal cohesion"]
w.to_csv(OUT / "TableS1_sensitivity.csv", index=False)
md += ["", "TABLES1", "| " + " | ".join(w.columns) + " |", "|" + "---|" * len(w.columns)]
md += ["| " + " | ".join(f"{x:,}" if isinstance(x, int) else str(x) for x in r) + " |" for r in w.values]

# ---------------------------------------------------------------- Table S2: exploratory
b = pd.read_csv(R / "sensitivity/sensitivity_modelB_global_exploratory.csv")
o = pd.read_csv(R / "sensitivity/exploratory_other_connectives.csv")
e3 = pd.read_csv(R / "sensitivity/exploratory_causal_connectives_predict_causal_questions.csv")
rows = [["Model B, global cohesion: " + v.split(" ", 1)[1].split(" (")[0].lower(), f"{n:,}", ci(a, l, u), p_apa(p)]
        for v, n, a, l, u, p in zip(b.variant, b.n_questions, b.OR, b.OR_lo, b.OR_hi, b.p)]
rows += [[f"Model A, {k} connectives (within story)", "9,601", ci(a, l, u), p_apa(p)] for k, a, l, u, p in zip(o.connective, o.OR, o.OR_lo, o.OR_hi, o.p)]
rows += [["Causal cohesion (within story) predicting a causal-relationship question", f"{int(e3.n[0]):,}", ci(e3.OR[0], e3.OR_lo[0], e3.OR_hi[0]), p_apa(e3.p[0])]]
t4 = pd.DataFrame(rows, columns=["Exploratory analysis", "Questions", "OR [95% CI]", "*p*"])
t4.to_csv(OUT / "TableS2_exploratory.csv", index=False)
md += ["", "TABLES2", "| " + " | ".join(t4.columns) + " |", "|" + "---|" * len(t4.columns)]
md += ["| " + " | ".join(map(str, r)) + " |" for r in t4.values]

ex = pd.read_csv(R / "sensitivity/exploratory_element_by_cohesion.csv")
ex["cell"] = [ci(a, l, u) for a, l, u in zip(ex.OR, ex.OR_lo, ex.OR_hi)]
wx = ex.pivot_table(index=["element", "n"], columns="dimension", values="cell", aggfunc="first").reset_index()
wx = wx[["element", "n", "referential", "semantic (LSA)", "causal connectives"]]
lr = ex.drop_duplicates("dimension").set_index("dimension")
wx.loc[len(wx)] = ["Interaction test", "", *[f"χ^2^({int(lr.loc[k, 'LRT_df'])}) = {lr.loc[k, 'LRT_chisq']:.2f}, *p* = {p_apa(lr.loc[k, 'LRT_p'])}" for k in ["referential", "semantic (LSA)", "causal connectives"]]]
wx.columns = ["Narrative element", "Questions", "Referential", "Semantic (LSA)", "Causal cohesion"]
wx["Narrative element"] = wx["Narrative element"].str.capitalize()
wx.to_csv(OUT / "TableS3_element_by_cohesion.csv", index=False)
md += ["", "TABLES3", "| " + " | ".join(wx.columns) + " |", "|" + "---|" * len(wx.columns)]
md += ["| " + " | ".join(f"{x:,}" if isinstance(x, int) else str(x) for x in r) + " |" for r in wx.values]


# ---------------------------------------------------------------- Table 4: added analyses of the causal index
M = R / "mechanism"
parts = pd.read_csv(M / "causal_list_parts.csv").set_index("analysis")
pres = pd.read_csv(M / "presence_and_nonlinearity.csv").set_index("analysis")
ans = pd.read_csv(M / "answer_sentence_models.csv").set_index("analysis")
def row(lab, r): return [lab, f"{int(r.n):,}", ci(r.OR, r.OR_lo, r.OR_hi), p_apa(r.p)]
rows = [["**Parts of the causal list (within story, per SD)**", "", "", ""],
        row("All listed items (main analysis)", parts.loc["All listed items (main analysis)"]),
        row("Causal connectives only", parts.loc["Causal connectives only"]),
        row("*because* only", parts.loc["'because' only"]),
        row("Causal verbs and nouns only", parts.loc["Causal verbs and nouns only"]),
        row("Other listed items only", parts.loc["Other listed items only"]),
        row("Causal connectives only, causal-relationship questions", parts.loc["Causal connectives only, causal-relationship questions"]),
        ["**Form of the association**", "", "", ""],
        row("Any listed item present (within story)", pres.loc["Any listed item present (within story)"]),
        row("Within-story incidence, quartile 2 vs. 1", pres.loc["Quartile 2 vs 1 of within-story incidence"]),
        row("Quartile 3 vs. 1", pres.loc["Quartile 3 vs 1"]),
        row("Quartile 4 vs. 1", pres.loc["Quartile 4 vs 1"]),
        ["**Answer sentence**", "", "", ""],
        row("Answer sentence contains a causal connective", ans.loc["Answer sentence contains a causal connective (adjusted for section incidence)"]),
        row("Listed items outside the answer sentence (within story, per SD)", ans.loc["Listed items outside the answer sentence (within story)"])]
RV = R / "further_checks"
pos = pd.read_csv(RV / "section_position.csv").set_index("analysis")
nan_ = pd.read_csv(RV / "non_answer_sentences.csv").set_index("analysis")
rows += [["**Further checks**", "", "", ""],
         row("Causal cohesion, adjusted for section position", pos.loc["Causal cohesion, position-adjusted"]),
         row("Causal cohesion, causal-relationship questions, adjusted for position", pos.loc["Causal cohesion, causal-relationship questions, position-adjusted"]),
         row("Causal cohesion, whole section (sections with a non-answer sentence)", nan_.loc["Causal cohesion, whole section (same questions)"]),
         row("Causal cohesion in sentences that answer no question (same sections)", nan_.loc["Causal cohesion outside every answer sentence"]),
         row("Causal connectives in sentences that answer no question (same sections)", nan_.loc["Causal connectives outside every answer sentence"])]
t5 = pd.DataFrame(rows, columns=["Analysis", "Questions", "OR [95% CI]", "*p*"])
t5.to_csv(OUT / "Table4_causal_index_added_analyses.csv", index=False)
md += ["", "TABLE4", "| " + " | ".join(t5.columns) + " |", "|" + "---|" * len(t5.columns)]
md += ["| " + " | ".join(map(str, x)) + " |" for x in t5.values]

# ---------------------------------------------------------------- Table S4: out-of-sample prediction
cvs = pd.read_csv(RV / "cross_validation_summary.csv").set_index("model")
cvd = pd.read_csv(RV / "cross_validation_differences.csv")
lab = {"baseline": "Narrative element, FKGL and log length (baseline)", "plus_causal": "Baseline + causal cohesion (within and between)",
       "plus_all_cohesion": "Baseline + all three cohesion dimensions", "cohesion_and_readability_only": "Cohesion, FKGL and log length only (no narrative element)"}
trs = []
for m in ["baseline", "plus_causal", "plus_all_cohesion", "cohesion_and_readability_only"]:
    r = cvs.loc[m]
    d_auc = {"plus_causal": cvd.dAUC_causal, "plus_all_cohesion": cvd.dAUC_all}.get(m)
    trs.append([lab[m], f"{r.AUC_mean:.3f}", f"{r.log_loss:.4f}", f"{r.brier:.4f}",
                "-" if d_auc is None else f"+{d_auc.mean():.4f} ({d_auc.min():.4f} to {d_auc.max():.4f})"])
ts4 = pd.DataFrame(trs, columns=["Model", "AUC", "Log-loss", "Brier score", "AUC gain over baseline (range over repeats)"])
ts4.to_csv(OUT / "TableS4_cross_validation.csv", index=False)
md += ["", "TABLES4", "| " + " | ".join(ts4.columns) + " |", "|" + "---|" * len(ts4.columns)]
md += ["| " + " | ".join(map(str, x)) + " |" for x in ts4.values]

import re as _re
def _typo(line):
    if not line.startswith("|") or set(line) <= set("|-"):
        return line
    line = _re.sub(r"(?<![\w.])-0\.000\b", "0.000", line)
    line = _re.sub(r"(?<![\w])-(?=\d)", "\u2212", line)        # minus sign
    line = _re.sub(r"\|\s*-\s*(?=\|)", "| \u2013 ", line)       # empty cell: en dash
    return line
md = [_typo(l) for l in md]
(OUT / "tables_manuscript.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
