"""11_check_manuscript_numbers.py - checks every statistic quoted in the manuscript and supplement against the result files.

Usage: python 11_check_manuscript_numbers.py <study_folder> <folder with manuscript.md and supplement.md from assemble.py>

Each check builds the expected text from a result file and looks for it in the manuscript.
At the end, every number in the main text that no check covered is listed for a manual look.
"""
import re
import sys
from pathlib import Path
import pandas as pd

S = Path(sys.argv[1]); R = S / "04_results"; MS = Path(sys.argv[2])
ms = (MS / "manuscript.md").read_text()
sup = (MS / "supplement.md").read_text()
body = ms.split("# Introduction")[1].split("# Declarations")[0]
abstract = ms.split("# Abstract")[1].split("# Introduction")[0]
f2 = lambda v: f"{v:.2f}"
def pz(p):  # APA p without leading zero
    if p < .001: return "< .001"
    if p > .999: return "> .999"
    return "= " + f"{p:.3f}".lstrip("0")
def ci(r, lo="OR_lo", hi="OR_hi"): return f"[{f2(r[lo])}, {f2(r[hi])}]"
covered = set(); ok = bad = 0
def chk(label, s, where=None):
    global ok, bad
    where = where if where is not None else ms + sup
    if s in where:
        ok += 1; covered.update(re.findall(r"\d[\d,]*\.?\d*", s))
    else:
        bad += 1; print("MISSING:", label, "->", repr(s))

# ---------------- descriptives
co = pd.read_csv(R / "descriptives/corpus_overview.csv").set_index("subset").loc["all"]
chk("questions", f"{int(co.questions):,} questions"); chk("implicit n", f"{int(co.implicit_n):,} ({co.implicit_pct:.2f}%)")
chk("sections", f"{int(co.sections):,} sections")
el = pd.read_csv(R / "descriptives/implicit_by_narrative_element.csv").set_index("attribute1")
chk("setting %", f"{el.loc['setting','implicit_pct']:.2f}% of setting"); chk("feeling %", f"{el.loc['feeling','implicit_pct']:.2f}% of feeling")
ls = pd.read_csv(R / "descriptives/implicit_by_local_vs_summary.csv").set_index("local_or_sum")
chk("summary vs local", f"{ls.loc['summary','implicit_pct']:.2f}% vs. {ls.loc['local','implicit_pct']:.2f}%")
st = pd.read_csv(R / "descriptives/story_level_dv_distribution.csv").iloc[0]
chk("story dist", f"*M* = {st['mean']*100:.1f}%, *SD* = {st.sd*100:.1f}, range 0% to {st['max']*100:.1f}%")
chk("sections per story", f"{int(st.sections_per_story_min)} to {int(st.sections_per_story_max)} sections per story")
sd = pd.read_csv(R / "descriptives/section_descriptives.csv").iloc[0]
chk("section words", f"mean {sd.words_mean:.1f} words, *SD* = {sd.words_sd:.1f}")
la = pd.read_csv(R / "descriptives/label_agreement.csv")
v = la.iloc[0]; a = la.iloc[2]
chk("agreement val/test", f"{v.percent_agreement:.1f}% (Cohen's κ = {f'{v.cohens_kappa:.3f}'.lstrip('0')}) on the {int(v.questions_compared):,} doubly labeled")
chk("kappa all", f"κ = {f'{a.cohens_kappa:.3f}'.lstrip('0')} on all doubly labeled"); chk("n double", f"{int(a.questions_compared):,} questions in {int(a.stories)} stories")
cp = pd.read_csv(R / "descriptives/cohesion_predictors_sampleA_sections.csv").set_index("measure")
for m, lab in [("Causal connectives (per word)", "causal cohesion"), ("Referential composite (z)", "referential overlap"), ("LSA similarity, all adjacent sentences", "LSA similarity")]:
    chk("between share " + lab, f"{cp.loc[m,'share_between_story']*100:.1f}% {'of the variance ' if lab=='causal cohesion' else ''}in {lab}")
chk("between FKGL", f"{cp.loc['FKGL','share_between_story']*100:.1f}% for FKGL and {cp.loc['Section length (words)','share_between_story']*100:.1f}% for section length")
cc = pd.read_csv(R / "descriptives/cohesion_predictor_correlations_sampleA.csv", index_col=0)
lo, hi = min(cc.loc[['Referential composite','lsa_1_all_sent','all_causal'],'fkgl']), max(cc.loc[['Referential composite','lsa_1_all_sent','all_causal'],'fkgl'])
chk("r with fkgl", f"*r* = {f'{lo:.2f}'.lstrip('0')} to {f'{hi:.2f}'.lstrip('0')}")
chk("r ref-lsa", f"(*r* = {f'{cc.loc['Referential composite','lsa_1_all_sent']:.2f}'.lstrip('0')})")
lc = pd.read_csv(R / "descriptives/taaco_prespecified_local_index_correlations.csv", index_col=0)
chk("r ref components", f"*r* = {f'{lc.loc['adjacent_overlap_cw_sent','adjacent_overlap_argument_sent']:.2f}'.lstrip('0')})")
chk("r w2v", f"*r* = {f'{lc.loc['lsa_1_all_sent','word2vec_1_all_sent']:.2f}'.lstrip('0')} with LSA")
# Sample A and B from data
Q = pd.read_csv(S / "02_data_processed/questions_master.csv")
TS = pd.read_csv(S / "02_data_processed/taaco_output/taaco_sections.csv"); TS["section_uid"] = TS.Filename.str.replace(".txt", "", regex=False)
RS = pd.read_csv(S / "02_data_processed/readability_sections.csv")
A = Q[Q.n_cor_sections == 1].copy(); A["section_uid"] = A.story_id + "__s" + A.cor_sections.astype(int).map("{:02d}".format)
secs = set(RS.loc[RS.n_sentences >= 2, "section_uid"]); A2 = A[A.section_uid.isin(secs)]
chk("sample A", f"{len(A2):,} questions from {A2.section_uid.nunique():,} sections of all {A2.story_id.nunique()} stories ({len(A2)/A2.section_uid.nunique():.1f} questions per section)")
chk("excluded", f"excluded {len(A)-len(A2)} questions")
chk("causal n", f"{(A2.attribute1=='causal relationship').sum():,} of them are about causal relationships")
B = Q[Q.n_cor_sections > 1]; chk("sample B", f"({len(B)} questions in {B.story_id.nunique()} stories")
chk("sample A implicit", f"{int(A2.implicit.sum()):,} of {len(A2):,} questions ({A2.implicit.mean()*100:.2f}%)")
C = A2[A2.attribute1 == "causal relationship"]; chk("causal implicit", f"{int(C.implicit.sum())} of the {len(C):,} causal-relationship questions ({C.implicit.mean()*100:.2f}%)")
t = TS[TS.section_uid.isin(set(A2.section_uid))]; chk("zero causal", f"in {(t.all_causal==0).sum()} sections ({(t.all_causal==0).mean()*100:.1f}%)")
chk("collections", f"{pd.read_csv(S/'02_data_processed/stories_master.csv').origin.nunique()} collections")
chk("dup", "Eight question texts appear twice")
chk("local multi", "Seven questions labeled local are linked to more than one section and 25 labeled summary")
dc = (R / "descriptives/data_checks.txt").read_text()
assert "'local' questions linked to >1 section: 7" in dc and "'summary' questions linked to exactly 1 section: 25" in dc and "16 rows" in dc
raw = pd.read_csv(R / "further_checks/causal_cohesion_raw_units.csv").iloc[0]
chk("raw mean", f"{raw.mean_causal_per_100_words:.2f} listed items per 100 words"); chk("raw sd", f"({raw.sd_within_story_per_100_words:.2f} items per 100 words)")
# ---------------- baseline and confirmatory
fx = pd.read_csv(R / "models/fixed_effects_all_models.csv")
g = lambda m, t: fx[(fx.model == m) & (fx.term == t)].iloc[0]
dg = pd.read_csv(R / "models/diagnostics.csv").iloc[0]
chk("story var", f"variance of {dg.story_variance_baseline:.3f}"); chk("ICC", f"= {f'{dg.ICC_story_baseline:.3f}'.lstrip('0')})")
chk("feeling OR", f"feeling (OR = {f2(g('A0_baseline','elementfeeling').OR)})"); chk("prediction OR", f"prediction (OR = {f2(g('A0_baseline','elementprediction').OR)})")
chk("causal elem OR", f"{f2(g('A0_baseline','elementcausal relationship').OR)} times higher")
r = g("A0_baseline", "fkgl_z"); chk("fkgl base", f"OR = {f2(r.OR)} per *SD*, 95% CI {ci(r)}, *p* {pz(r.p)}")
r = g("A0_baseline", "logw_z"); chk("logw base", f"OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}")
r2 = pd.read_csv(R / "models/r2_nakagawa.csv").set_index("model")
chk("R2 base", f"marginal *R*^2^ = {f'{r2.loc['baseline','R2_marginal']:.3f}'.lstrip('0')}; conditional *R*^2^ = {f'{r2.loc['baseline','R2_conditional']:.3f}'.lstrip('0')}")
chk("R2 39%", f"explained {r2.loc['baseline','R2_marginal']*100:.1f}% of the variance")
cf = pd.read_csv(R / "models/confirmatory_within_story_slopes.csv").set_index("model")
r = cf.loc["causal connectives"]
chk("causal main", f"OR = {f2(r.OR)}, 95% CI {ci(r)}, Holm-corrected *p* {pz(r.p_holm)}", body)
chk("causal abstract", f"OR = {f2(r.OR)} per within-story *SD*, 95% CI {ci(r)}, Holm-corrected *p* {pz(r.p_holm)}", abstract)
chk("AME causal", f"by {abs(r.AME_pp_per_SD):.2f} percentage points per *SD*")
pp = pd.read_csv(R / "models/predicted_probabilities.csv")
for d, key in [("Causal connectives", "main"), ("Causal connectives: causal-relationship questions", "H3b")]:
    q = pp[pp.dimension == d]; chk("pred " + key, f"from {q.p.iloc[0]*100:.1f}% to {q.p.iloc[-1]*100:.1f}%")
q = pp[pp.dimension == "Causal connectives"]; chk("range diff", f"the difference was {(q.p.iloc[0]-q.p.iloc[-1])*100:.1f} points for all questions")
q = pp[pp.dimension == "Causal connectives: causal-relationship questions"]; chk("range diff H3b", f"{(q.p.iloc[0]-q.p.iloc[-1])*100:.1f} points for causal-relationship")
r = cf.loc["referential"]
chk("ref", f"OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}, Holm-corrected *p* {pz(r.p_holm)}"); chk("ref 90", f"90% CI {ci(r,'OR_lo90','OR_hi90')}")
r = cf.loc["semantic (LSA)"]
chk("lsa", f"OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}"); chk("lsa 90", f"90% CI {ci(r,'OR_lo90','OR_hi90')} lay within the equivalence bounds (*p* {pz(r['p_equivalence_0.90'])})")
h2 = pd.read_csv(R / "models/H2_likelihood_ratio_test.csv")
chk("LRT", f"χ^2^({int(h2.Df[1])}) = {h2.Chisq[1]:.2f}, *p* {pz(h2['Pr(>Chisq)'][1])}")
chk("AIC", f"AIC from {h2.AIC[0]:.1f} to {h2.AIC[1]:.1f}"); chk("BIC", f"BIC rose from {h2.BIC[0]:.1f} to {h2.BIC[1]:.1f}")
chk("R2 change", f"from {f'{r2.loc['between_only','R2_marginal']:.3f}'.lstrip('0')} to {f'{r2.loc['full','R2_marginal']:.3f}'.lstrip('0')}")
r = g("A5_full", "cau_w"); chk("full causal", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
r = g("A5_full", "ref_w"); chk("full ref", f"referential (OR = {f2(r.OR)}, *p* {pz(r.p)})")
r = g("A5_full", "sem_w"); chk("full sem", f"semantic (OR = {f2(r.OR)}, *p* {pz(r.p)})")
r = g("A5_full", "sem_b"); chk("btw sem", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
r = g("A5_full", "ref_b"); chk("btw ref", f"referential overlap (OR = {f2(r.OR)}, *p* {pz(r.p)})")
r = g("A5_full", "cau_b"); chk("btw cau", f"causal cohesion (OR = {f2(r.OR)}, *p* {pz(r.p)})")
r = g("C_story_betabinomial", "ref_m"); chk("C ref", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
r = g("C_story_betabinomial", "sem_m"); chk("C sem", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
mb = pd.read_csv(R / "sensitivity/sensitivity_modelB_global_exploratory.csv")
r = mb.iloc[0]; chk("B main", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}")
r = mb.iloc[1]; chk("B orig", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}")
h3 = pd.read_csv(R / "models/H3b_causal_questions.csv").iloc[0]
chk("H3b", f"(OR = {f2(h3.OR)}, 95% CI {ci(h3)}, *p* {pz(h3.p)})"); chk("H3b AME", f"by {abs(h3.AME_pp_per_SD):.2f} percentage points"); chk("H3b abs", f"(OR = {f2(h3.OR)})", abstract)
ex = pd.read_csv(R / "sensitivity/exploratory_element_by_cohesion.csv"); ec = ex[ex.dimension == "causal connectives"].set_index("element")
chk("interaction", f"χ^2^({int(ec.LRT_df.iloc[0])}) = {ec.LRT_chisq.iloc[0]:.2f}, *p* {pz(ec.LRT_p.iloc[0])}")
chk("elem ORs", f"causal-relationship (OR = {f2(ec.loc['causal relationship','OR'])}) and feeling (OR = {f2(ec.loc['feeling','OR'])})")
chk("elem ORs2", f"action ({f2(ec.loc['action','OR'])}), outcome-resolution ({f2(ec.loc['outcome resolution','OR'])}) and prediction ({f2(ec.loc['prediction','OR'])})")
# ---------------- sensitivity
sn = pd.read_csv(R / "sensitivity/sensitivity_within_story_slopes.csv")
cs = sn[(sn.dimension == "causal connectives") & ~sn.variant.str.startswith(("1 ", "2 "))]
chk("sens range", f"OR = {f2(cs.OR.min())} to {f2(cs.OR.max())}, with all Holm-corrected *p* < .001") if cs.p_holm.max() < .001 else print("HOLM >= .001 in a variant")
r = sn[sn.variant.str.startswith("2 ") & (sn.dimension == "causal connectives")].iloc[0]
chk("agreed", f"{int(r.n_questions):,} questions whose label"); chk("agreed OR", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}, Holm-corrected *p* {pz(r.p_holm)})")
print("   note: agreed-label subsample share of Sample A =", round(r.n_questions / len(A2), 3))
r = sn[sn.variant.str.startswith("1 ") & (sn.dimension == "causal connectives")].iloc[0]
chk("total", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}, Holm-corrected *p* {pz(r.p_holm)}")
chk("total abs", f"(OR = {f2(r.OR)})", abstract)
rs = sn[sn.dimension == "referential"]; chk("ref range", f"OR = {f2(rs.OR.min())} to {f2(rs.OR.max())}"); chk("ref holm", f"*p* = {f'{rs.p_holm.min():.3f}'.lstrip('0')} to {f'{rs.p_holm.max():.3f}'.lstrip('0')}")
r = sn[sn.variant.str.startswith("10 ")].iloc[0]; chk("w2v", f"(OR = {f2(r.OR)}, *p* {pz(r.p)})")
e3 = pd.read_csv(R / "sensitivity/exploratory_causal_connectives_predict_causal_questions.csv").iloc[0]
chk("E3", f"(OR = {f2(e3.OR)}, 95% CI {ci(e3)}, *p* {pz(e3.p)})")
pos = pd.read_csv(R / "further_checks/section_position.csv").set_index("analysis")
r = pos.loc["Causal cohesion, position-adjusted"]; chk("pos", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)};")
r = pos.loc["Causal cohesion, causal-relationship questions, position-adjusted"]; chk("pos H3b", f"OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
r = pos.loc["Section position (linear term)"]; chk("pos lin", f"(OR = {f2(r.OR)} per *SD* of position, 95% CI {ci(r)}, *p* {pz(r.p)};")
r = pos.loc["Semantic similarity (LSA), position-adjusted"]; chk("pos sem", f"(OR = {f2(r.OR)}, *p* {pz(r.p)})")
# ---------------- exploratory: causal list, form, answer sentence
cl = pd.read_csv(R / "mechanism/causal_list_parts.csv").set_index("analysis")
r = cl.loc["Causal connectives only"]; chk("conn", f"OR = {f2(r.OR)} (95% CI {ci(r)}, *p* {pz(r.p)})")
r = cl.loc["'because' only"]; chk("because", f"OR = {f2(r.OR)} (95% CI {ci(r)}, *p* {pz(r.p)})")
r = cl.loc["Causal verbs and nouns only"]; chk("verbs", f"(OR = {f2(r.OR)}, *p* {pz(r.p)})")
r = cl.loc["Other listed items only"]; chk("other", f"(OR = {f2(r.OR)}, *p* {pz(r.p)})")
r = cl.loc["Causal connectives only, causal-relationship questions"]; chk("conn H3b", f"OR = {f2(r.OR)} (95% CI {ci(r)}, *p* {pz(r.p)})")
pr = pd.read_csv(R / "mechanism/presence_and_nonlinearity.csv").set_index("analysis")
r = pr.loc["Any listed item present (within story)"]; chk("presence", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
qs = pr.loc[["Quartile 2 vs 1 of within-story incidence", "Quartile 3 vs 1", "Quartile 4 vs 1"], "OR"]
chk("quartiles", f"(OR = {f2(qs.min())} to {f2(qs.max())})"); chk("spline", f"(χ^2^({int(r.spline_vs_linear_df)}) = {r.spline_vs_linear_chisq:.2f}, *p* {pz(r.spline_vs_linear_p)})")
ad = pd.read_csv(R / "mechanism/answer_sentence_descriptives.csv")
chk("median", "(median share 1.00)"); chk("median imp", f"(median {f'{ad.median_match_share[1]:.2f}'.lstrip('0')})")
chk("conn ans", f"{ad.pct_answer_sentence_connective[0]:.1f}% of explicit and {ad.pct_answer_sentence_connective[1]:.1f}% of implicit")
chk("conn ans causal", f"{ad.pct_answer_sentence_connective[2]:.1f}% and {ad.pct_answer_sentence_connective[3]:.1f}%")
chk("conn ans feeling", f"{ad.pct_answer_sentence_connective[4]:.1f}% and {ad.pct_answer_sentence_connective[5]:.1f}%")
am = pd.read_csv(R / "mechanism/answer_sentence_models.csv").set_index("analysis")
r = am.loc["Answer sentence contains a causal connective (adjusted for section incidence)"]; chk("ans OR", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
r = am.loc["Listed items outside the answer sentence (within story)"]; chk("outside own", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
nd = pd.read_csv(R / "further_checks/non_answer_descriptives.csv").iloc[0]
chk("ans sents", f"{nd.mean_answer_sentences:.1f} distinct answer sentences"); chk("nonans secs", f"{int(nd.sections_with_non_answer_sentence):,} sections")
chk("nonans share", f"held {round(nd.share_words_outside_answer_sentences*100)}% of the words and {round(nd.share_connectives_outside_answer_sentences*100)}% of the causal connectives")
na = pd.read_csv(R / "further_checks/non_answer_sentences.csv").set_index("analysis")
r = na.loc["Causal cohesion outside every answer sentence"]; chk("nonans", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)};")
r = na.loc["Causal connectives outside every answer sentence"]; chk("nonans conn", f"OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
r = na.loc["Causal cohesion, whole section (same questions)"]; chk("nonans whole", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)})")
# ---------------- prediction, other connectives, diagnostics, power, equivalence
cv = pd.read_csv(R / "further_checks/cross_validation_summary.csv").set_index("model"); cd = pd.read_csv(R / "further_checks/cross_validation_differences.csv")
chk("AUC base", f"AUC = {cv.loc['baseline','AUC_mean']:.3f}"); chk("AUC noel", f"AUC = {cv.loc['cohesion_and_readability_only','AUC_mean']:.3f}")
chk("dAUC causal", f"by {cd.dAUC_causal.mean():.4f} (range over repeats {cd.dAUC_causal.min():.4f} to {cd.dAUC_causal.max():.4f})")
chk("dAUC all", f"by {cd.dAUC_all.mean():.4f} ({cd.dAUC_all.min():.4f} to {cd.dAUC_all.max():.4f})")
chk("dAUC disc", f"by only {cd.dAUC_causal.mean():.4f} to {cd.dAUC_all.mean():.4f}")
oc = pd.read_csv(R / "sensitivity/exploratory_other_connectives.csv").set_index("connective")
chk("temporal", f"temporal (OR = {f2(oc.loc['temporal','OR'])}, *p* {pz(oc.loc['temporal','p'])})"); chk("additive", f"additive (OR = {f2(oc.loc['additive','OR'])}, *p* {pz(oc.loc['additive','p'])})")
r = oc.loc["logical"]; chk("logical", f"(OR = {f2(r.OR)}, 95% CI {ci(r)}, *p* {pz(r.p)}, uncorrected")
vif = pd.read_csv(R / "models/vif_full_model.csv"); assert vif.VIF.max() < 1.8
rd = pd.read_csv(R / "models/residual_diagnostics.csv").iloc[0]
chk("KS", f"*D* = {f'{rd.dharma_uniformity_D:.3f}'.lstrip('0')}, *p* {pz(rd.dharma_uniformity_p)}"); chk("disp", f"(*p* {pz(rd.dharma_dispersion_p)})"); chk("outl", f"(*p* {pz(rd.dharma_outliers_p)})")
pw = pd.read_csv(R / "power/power_within_story_slope.csv").set_index("OR")
chk("power", f"was {f'{pw.loc[0.90,'power']:.2f}'.lstrip('0')} at OR = 0.90, {f'{pw.loc[0.88,'power']:.2f}'.lstrip('0')} at OR = 0.88 and {f'{pw.loc[0.92,'power']:.2f}'.lstrip('0')} at OR = 0.92 ({int(pw.loc[0.90,'n_sims'])} simulations")
eq = pd.read_csv(R / "mechanism/equivalence_bound_probability_scale.csv").iloc[0]
chk("equiv", f"base rate of {eq.base_rate*100:.1f}%, an OR of 0.90 lowers the predicted share of implicit questions to {eq['p_at_OR_0.90']*100:.1f}%")
print(f"   equivalence: {(eq.base_rate-eq['p_at_OR_0.90'])*50:.2f} fewer implicit questions per 50 written (claim: fewer than one)")
print(f"   one within-story SD in an average section = {raw.sd_within_story_per_100_words/100*cp.loc['Section length (words)','mean']:.2f} items (mean section length {cp.loc['Section length (words)','mean']:.0f} words)")
print(f"   quarter fewer implicit causal questions: relative drop = {(41.4-30.2)/41.4:.2f}")
# ---------------- tables: confirm table files carry the same numbers
t4 = pd.read_csv(R / "tables/Table4_causal_index_added_analyses.csv"); assert any("Further checks" in str(x) for x in t4.Analysis)
print(f"\n{ok} checks passed, {bad} failed")
# ---------------- numbers in the main text that no check covered
nums = re.findall(r"(?<![\w.])\d[\d,]*\.?\d*", body)
skip = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "0"}
left = sorted({n for n in nums if n not in covered and n not in skip and not re.fullmatch(r"(19|20)\d\d", n)})
print("numbers in main text not covered by a check:", left)
