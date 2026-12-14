"""
01_build_dataset.py
FairytaleQA Cohesion Study -- build analysis-ready files from the official FairytaleQA release.

Usage:
    python 01_build_dataset.py <path_to_FairytaleQAData_repo> <study_folder> <commit_hash>

What it does (no cohesion-DV or readability-DV association is computed here):
  1. Copies the raw GitHub release (without .git) into 01_data_raw/ and records provenance.
  2. Builds three master tables: questions, sections, stories.
  3. Writes plain-text TAACO input files at two levels:
       - sections/          one file per section, original paragraph breaks kept
       - stories_sectionpara/  one file per story, each SECTION = one paragraph (primary for global cohesion)
       - stories_origpara/     one file per story, original paragraphs kept (sensitivity)
  4. Computes surface readability (FKGL and its components; spaCy sentences, pyphen syllables).
  5. Writes descriptive statistics and data checks, plus explicit/implicit label agreement on val/test.
"""
import sys, os, re, shutil, json, datetime
import pandas as pd
import numpy as np

repo, study, commit = sys.argv[1], sys.argv[2], sys.argv[3]

RAW = os.path.join(study, "01_data_raw")
PROC = os.path.join(study, "02_data_processed")
RES = os.path.join(study, "04_results", "descriptives")
for d in [RAW, PROC, RES]:
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- 1. raw copy + provenance
dst = os.path.join(RAW, "FairytaleQAData")
if os.path.exists(dst):
    shutil.rmtree(dst)
shutil.copytree(repo, dst, ignore=shutil.ignore_patterns(".git", "img"))
with open(os.path.join(RAW, "SOURCE.txt"), "w") as f:
    f.write(
        "Source: https://github.com/uci-soe/FairytaleQAData\n"
        f"Commit: {commit}\n"
        f"Downloaded: {datetime.date.today().isoformat()}\n"
        "License: Apache-2.0 (see FairytaleQAData/LICENSE)\n"
        "Citation: Xu, Y., Wang, D., Yu, M., et al. (2022). Fantastic Questions and Where to Find Them: "
        "FairytaleQA - An Authentic Dataset for Narrative Comprehension. ACL 2022. "
        "https://doi.org/10.18653/v1/2022.acl-long.34\n"
        "The 'img' folder of the repository was not copied (figures only).\n"
    )

checks = []  # human-readable data checks

# ---------------------------------------------------------------- 2. read release
meta = pd.read_csv(os.path.join(repo, "story_meta.csv"), dtype=str, keep_default_na=False)
meta = meta.rename(columns={"filename": "story_id"})
for c in ["sections", "words", "questions"]:
    meta[c] = pd.to_numeric(meta[c])

def clean_text_paragraphs(text):
    """Split a section into paragraphs on blank lines; join soft line breaks inside a paragraph."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    paras = re.split(r"\n\s*\n", text)
    paras = [re.sub(r"\s*\n\s*", " ", p).strip() for p in paras]
    paras = [re.sub(r"[ \t]+", " ", p) for p in paras if p]
    return paras

def parse_sections(s):
    parts = [p.strip() for p in re.split(r"[,;]", str(s)) if p.strip()]
    out = []
    for p in parts:
        if re.fullmatch(r"\d+", p):
            out.append(int(p))
        elif re.fullmatch(r"\d+\s*-\s*\d+", p):
            a, b = [int(x) for x in re.split(r"\s*-\s*", p)]
            out.extend(range(a, b + 1))
        else:
            return None
    return out

q_rows, s_rows = [], []
for split in ["train", "val", "test"]:
    qdir = os.path.join(repo, "data-by-train-split", "questions", split)
    sdir = os.path.join(repo, "data-by-train-split", "section-stories", split)
    for fn in sorted(os.listdir(qdir)):
        if not fn.endswith("-questions.csv"):
            continue
        fsid = fn[: -len("-questions.csv")]          # file stem as released (one file is capitalised: "Snow-man")
        sid = fsid.lower()                             # story_meta.csv uses lower-case ids
        q = pd.read_csv(os.path.join(qdir, fn), dtype=str, keep_default_na=False)
        st = pd.read_csv(os.path.join(sdir, fsid + "-story.csv"), dtype=str, keep_default_na=False)
        st["section"] = st["section"].astype(int)
        # The release numbers two different sections "5" in one story (remarkable-rocket). Questions can only
        # point to the first; later duplicates keep their text (and their place in the story) as "<n>b".
        st["dup_index"] = st.groupby("section").cumcount()
        st["order"] = range(len(st))
        if (st["dup_index"] > 0).any():
            checks.append(f"Duplicated section numbers in {sid}: {st.loc[st.dup_index > 0, 'section'].tolist()} "
                          "(later copies kept as separate sections with suffix 'b'; questions link to the first)")
        secset = set(st["section"])
        for _, r in st.iterrows():
            s_rows.append({"story_id": sid, "split": split, "section": r["section"], "dup_index": r["dup_index"],
                           "order": r["order"], "raw_text": r["text"]})
        for _, r in q.iterrows():
            secs = parse_sections(r.get("cor_section", ""))
            q_rows.append({
                "story_id": sid, "split": split,
                "question_id": r.get("question_id", ""),
                "local_or_sum": r.get("local-or-sum", "").strip().lower(),
                "cor_section_raw": r.get("cor_section", ""),
                "cor_sections": ";".join(map(str, secs)) if secs else "",
                "n_cor_sections": len(secs) if secs else np.nan,
                "cor_section_valid": bool(secs) and all(s in secset for s in secs),
                "attribute1": r.get("attribute1", "").strip().lower(),
                "attribute2": r.get("attribute2", "").strip().lower(),
                "ex_or_im1": r.get("ex-or-im1", "").strip().lower(),
                "ex_or_im2": r.get("ex-or-im2", "").strip().lower(),
                "question": r.get("question", ""),
                "answer1": r.get("answer1", ""),
            })

Q = pd.DataFrame(q_rows)
S = pd.DataFrame(s_rows)
meta["story_id"] = meta["story_id"].str.lower()
assert meta["story_id"].is_unique
Q = Q.merge(meta[["story_id", "origin"]], on="story_id", how="left")
S = S.merge(meta[["story_id", "origin"]], on="story_id", how="left")
checks.append(f"Questions with no matching story in story_meta.csv: {int(Q['origin'].isna().sum())}")

Q["implicit"] = Q["ex_or_im1"].map({"implicit": 1, "explicit": 0})
Q["implicit_2"] = Q["ex_or_im2"].map({"implicit": 1, "explicit": 0})
Q.insert(0, "q_uid", Q["story_id"] + "__q" + Q["question_id"].astype(str))

# ---------------------------------------------------------------- checks on questions
checks.append(f"Stories in story_meta.csv: {len(meta)}; stories with question files: {Q.story_id.nunique()}; "
              f"stories with section files: {S.story_id.nunique()}")
checks.append(f"Questions read: {len(Q)}; sum of story_meta 'questions': {int(meta['questions'].sum())}")
checks.append(f"Sections read: {len(S)}; sum of story_meta 'sections': {int(meta['sections'].sum())}")
checks.append("ex-or-im1 values: " + json.dumps(Q["ex_or_im1"].value_counts(dropna=False).to_dict()))
checks.append("ex-or-im2 values (val/test only expected): " +
              json.dumps(Q.groupby("split")["ex_or_im2"].apply(lambda x: (x != "").sum()).to_dict()) + " non-empty per split")
checks.append("local-or-sum values: " + json.dumps(Q["local_or_sum"].value_counts(dropna=False).to_dict()))
checks.append("attribute1 values: " + json.dumps(Q["attribute1"].value_counts(dropna=False).to_dict()))
checks.append("attribute2 non-empty: " + str(int((Q["attribute2"] != "").sum())) + " -> " +
              json.dumps(Q.loc[Q["attribute2"] != "", "attribute2"].value_counts().to_dict()))
bad = Q[~Q["cor_section_valid"]]
checks.append(f"Questions whose cor_section could not be parsed or points to a missing section: {len(bad)}")
if len(bad):
    checks.append("  examples: " + json.dumps(bad[["q_uid", "cor_section_raw"]].head(15).values.tolist()))
mism = Q[(Q["local_or_sum"] == "local") & (Q["n_cor_sections"] > 1)]
checks.append(f"'local' questions linked to >1 section: {len(mism)}")
mism2 = Q[(Q["local_or_sum"] == "summary") & (Q["n_cor_sections"] == 1)]
checks.append(f"'summary' questions linked to exactly 1 section: {len(mism2)}")
dup = Q.duplicated(subset=["story_id", "question"], keep=False)
Q["dup_question_in_story"] = dup.astype(int)
checks.append(f"Exact duplicate question texts within a story: {int(dup.sum())} rows "
              f"({int(Q[dup].groupby(['story_id','question'])['implicit'].nunique().gt(1).sum())} pairs with different labels); "
              "flagged in questions_master.dup_question_in_story")
qcount = Q.groupby("story_id").size().rename("n_q_read")
cmp_ = meta.set_index("story_id")[["questions"]].join(qcount)
checks.append(f"Stories where question count differs from story_meta: {int((cmp_['questions'] != cmp_['n_q_read']).sum())}")

# ---------------------------------------------------------------- sections table + texts
S["paragraphs"] = S["raw_text"].apply(clean_text_paragraphs)
S["n_paragraphs"] = S["paragraphs"].apply(len)
S["text_clean"] = S["paragraphs"].apply(lambda ps: "\n\n".join(ps))
S["n_words_ws"] = S["text_clean"].str.split().apply(len)
S["section_uid"] = (S["story_id"] + "__s" + S["section"].astype(int).map(lambda x: f"{x:02d}")
                    + S["dup_index"].map(lambda d: "" if d == 0 else "b" * d))
assert S["section_uid"].is_unique
S = S.sort_values(["story_id", "order"]).reset_index(drop=True)

# local question counts per section (DV counts are stored; no association computed)
loc = Q[(Q["local_or_sum"] == "local") & Q["cor_section_valid"] & (Q["n_cor_sections"] == 1)].copy()
loc["section"] = loc["cor_sections"].astype(int)
loc["dup_index"] = 0
agg = loc.groupby(["story_id", "section", "dup_index"]).agg(n_q_local=("implicit", "size"), n_implicit_local=("implicit", "sum")).reset_index()
S = S.merge(agg, on=["story_id", "section", "dup_index"], how="left")
S[["n_q_local", "n_implicit_local"]] = S[["n_q_local", "n_implicit_local"]].fillna(0).astype(int)

ti = os.path.join(PROC, "taaco_input")
for sub in ["sections", "stories_sectionpara", "stories_origpara"]:
    p = os.path.join(ti, sub)
    if os.path.exists(p):
        shutil.rmtree(p)
    os.makedirs(p)
for _, r in S.iterrows():
    with open(os.path.join(ti, "sections", r["section_uid"] + ".txt"), "w", encoding="utf-8") as f:
        f.write(r["text_clean"] + "\n")
for sid, g in S.groupby("story_id", sort=True):
    g = g.sort_values("order")
    with open(os.path.join(ti, "stories_sectionpara", sid + ".txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(" ".join(ps) for ps in g["paragraphs"]) + "\n")
    with open(os.path.join(ti, "stories_origpara", sid + ".txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(p for ps in g["paragraphs"] for p in ps) + "\n")

# ---------------------------------------------------------------- readability
# Sentences: spaCy en_core_web_sm (the same segmenter TAACO 2.1.3 uses), sentences split within paragraphs.
# Words: tokens containing at least one letter. Syllables: pyphen en_US hyphenation points + 1
# (the method of textstat 0.7.x, the tool FairytaleQA's authors used to screen stories).
# FKGL = 0.39*(words/sentences) + 11.8*(syllables/words) - 15.59 (Kincaid et al., 1975).
import spacy, pyphen
nlp = spacy.load("en_core_web_sm", disable=["ner"])
dic = pyphen.Pyphen(lang="en_US")
def syl(w):
    w = re.sub(r"[^A-Za-z]", "", w)
    return max(1, len(dic.positions(w)) + 1) if w else 0
def counts(text):
    nw = ns = nsyl = nch = 0
    for para in text.split("\n\n"):
        doc = nlp(para)
        sents = [s for s in doc.sents if any(t.is_alpha for t in s)]
        ns += len(sents)
        for t in doc:
            if re.search(r"[A-Za-z]", t.text) and not t.is_punct:
                nw += 1
                nsyl += syl(t.text)
                nch += len(re.sub(r"[^A-Za-z]", "", t.text))
    return nw, ns, nsyl, nch
def readab_from(nw, ns, nsyl, nch):
    wps, spw = nw / ns, nsyl / nw
    return {"n_words": nw, "n_sentences": ns, "n_syllables": nsyl,
            "words_per_sentence": wps, "syllables_per_word": spw, "chars_per_word": nch / nw,
            "fkgl": 0.39 * wps + 11.8 * spw - 15.59,
            "flesch_reading_ease": 206.835 - 1.015 * wps - 84.6 * spw}
cnt = S["text_clean"].apply(counts)
S[["_nw", "_ns", "_nsyl", "_nch"]] = pd.DataFrame(cnt.tolist(), index=S.index)
RS = pd.concat([S[["section_uid", "story_id", "section"]],
                pd.DataFrame([readab_from(*r) for r in S[["_nw", "_ns", "_nsyl", "_nch"]].values], index=S.index)], axis=1)
tot = S.groupby("story_id")[["_nw", "_ns", "_nsyl", "_nch"]].sum()
RT = pd.DataFrame([{"story_id": sid, **readab_from(*r)} for sid, r in zip(tot.index, tot.values)])
S = S.drop(columns=["_nw", "_ns", "_nsyl", "_nch"])
RS.to_csv(os.path.join(PROC, "readability_sections.csv"), index=False)
RT.to_csv(os.path.join(PROC, "readability_stories.csv"), index=False)
checks.append(f"Readability: spaCy {spacy.__version__} ({nlp.meta['name']} {nlp.meta['version']}), pyphen {pyphen.__version__ if hasattr(pyphen, '__version__') else 'n/a'}")

# ---------------------------------------------------------------- stories table
T = meta.copy()
T = T.rename(columns={"sections": "n_sections_meta", "words": "n_words_meta", "questions": "n_questions_meta"})
qa = Q.groupby("story_id").agg(
    n_questions=("implicit", "size"), n_implicit=("implicit", "sum"),
    n_local=("local_or_sum", lambda x: (x == "local").sum()),
    n_summary=("local_or_sum", lambda x: (x == "summary").sum())).reset_index()
sa = S.groupby("story_id").agg(n_sections=("section", "size"), n_paragraphs=("n_paragraphs", "sum"),
                               n_words_ws=("n_words_ws", "sum")).reset_index()
T = T.merge(qa, on="story_id", how="left").merge(sa, on="story_id", how="left")
T["prop_implicit"] = T["n_implicit"] / T["n_questions"]

# ---------------------------------------------------------------- save master tables
Q.to_csv(os.path.join(PROC, "questions_master.csv"), index=False)
S.drop(columns=["paragraphs", "raw_text"]).to_csv(os.path.join(PROC, "sections_master.csv"), index=False)
T.to_csv(os.path.join(PROC, "stories_master.csv"), index=False)

# ---------------------------------------------------------------- descriptives
def overview(df_q, df_s, label):
    return {
        "subset": label, "stories": df_q.story_id.nunique(), "sections": len(df_s), "questions": len(df_q),
        "implicit_n": int(df_q.implicit.sum()), "implicit_pct": round(100 * df_q.implicit.mean(), 2),
        "summary_q_n": int((df_q.local_or_sum == "summary").sum()),
        "summary_q_pct": round(100 * (df_q.local_or_sum == "summary").mean(), 2),
    }
ov = [overview(Q, S, "all")] + [overview(Q[Q.split == s], S[S.split == s], s) for s in ["train", "val", "test"]]
pd.DataFrame(ov).to_csv(os.path.join(RES, "corpus_overview.csv"), index=False)

ab = Q.groupby("attribute1").agg(n=("implicit", "size"), implicit_n=("implicit", "sum"))
ab["implicit_pct"] = (100 * ab.implicit_n / ab.n).round(2)
ab["share_of_all_q_pct"] = (100 * ab.n / len(Q)).round(2)
ab.sort_values("n", ascending=False).to_csv(os.path.join(RES, "implicit_by_narrative_element.csv"))

ls_ = Q.groupby("local_or_sum").agg(n=("implicit", "size"), implicit_n=("implicit", "sum"))
ls_["implicit_pct"] = (100 * ls_.implicit_n / ls_.n).round(2)
ls_.to_csv(os.path.join(RES, "implicit_by_local_vs_summary.csv"))

pi = T["prop_implicit"]
dist = pd.DataFrame([{
    "stories": len(T), "mean": pi.mean(), "sd": pi.std(), "min": pi.min(), "q25": pi.quantile(.25),
    "median": pi.median(), "q75": pi.quantile(.75), "max": pi.max(),
    "n_stories_0pct": int((pi == 0).sum()), "n_stories_100pct": int((pi == 1).sum()),
    "questions_per_story_min": T.n_questions.min(), "questions_per_story_median": T.n_questions.median(),
    "questions_per_story_max": T.n_questions.max(),
    "sections_per_story_mean": T.n_sections.mean(), "sections_per_story_min": T.n_sections.min(),
    "sections_per_story_max": T.n_sections.max(),
}]).round(4)
dist.to_csv(os.path.join(RES, "story_level_dv_distribution.csv"), index=False)

sec = pd.DataFrame([{
    "sections": len(S), "words_mean": S.n_words_ws.mean(), "words_sd": S.n_words_ws.std(),
    "words_min": S.n_words_ws.min(), "words_max": S.n_words_ws.max(),
    "paragraphs_mean": S.n_paragraphs.mean(), "paragraphs_min": S.n_paragraphs.min(),
    "paragraphs_max": S.n_paragraphs.max(),
    "sections_with_1_paragraph": int((S.n_paragraphs == 1).sum()),
    "sections_with_no_local_question": int((S.n_q_local == 0).sum()),
}]).round(2)
sec.to_csv(os.path.join(RES, "section_descriptives.csv"), index=False)

def rdesc(df, level):
    out = {"level": level}
    for v in ["fkgl", "flesch_reading_ease", "words_per_sentence", "syllables_per_word", "chars_per_word"]:
        for st_ in ["mean", "std", "min", "max"]:
            out[f"{v}_{st_}"] = getattr(df[v], st_)()
    return out
rd = pd.DataFrame([rdesc(RT, "story"), rdesc(RS, "section")]).round(3)
rd.to_csv(os.path.join(RES, "readability_descriptives.csv"), index=False)
# FKGL is (nearly) a linear function of its two components -> document the collinearity
X = RT[["words_per_sentence", "syllables_per_word"]].assign(c=1.0).values
beta, *_ = np.linalg.lstsq(X, RT["fkgl"].values, rcond=None)
pred = X @ beta
r2 = 1 - ((RT["fkgl"] - pred) ** 2).sum() / ((RT["fkgl"] - RT["fkgl"].mean()) ** 2).sum()
checks.append(f"Story level: R^2 of FKGL regressed on words/sentence + syllables/word = {r2:.4f} "
              f"(coefs {beta[0]:.3f}, {beta[1]:.3f}, intercept {beta[2]:.3f})")
checks.append(f"Story-level FKGL range (this script): {RT.fkgl.min():.2f} to {RT.fkgl.max():.2f}; "
              f"section-level: {RS.fkgl.min():.2f} to {RS.fkgl.max():.2f}")

# ---------------------------------------------------------------- label agreement
def agreement(sub, label):
    sub = sub[sub.implicit.notna() & sub.implicit_2.notna()]
    a, b = sub.implicit.astype(int), sub.implicit_2.astype(int)
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    tab = pd.crosstab(a, b).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    return {"subset": label, "questions_compared": len(sub), "stories": sub.story_id.nunique(),
            "percent_agreement": round(100 * po, 2), "cohens_kappa": round((po - pe) / (1 - pe), 4),
            "a1_implicit_pct": round(100 * a.mean(), 2), "a2_implicit_pct": round(100 * b.mean(), 2),
            "both_explicit": int(tab.loc[0, 0]), "a1_exp_a2_imp": int(tab.loc[0, 1]),
            "a1_imp_a2_exp": int(tab.loc[1, 0]), "both_implicit": int(tab.loc[1, 1])}
checks.append("ex-or-im2 values (all splits): " + json.dumps(Q["ex_or_im2"].value_counts().to_dict()) +
              " ('doubt' and empty are excluded from agreement)")
agree = pd.DataFrame([agreement(Q[Q.split.isin(["val", "test"])], "val+test (designed double annotation)"),
                      agreement(Q[Q.split == "train"], "train stories that also carry a second label"),
                      agreement(Q, "all double-labelled questions")])
agree.to_csv(os.path.join(RES, "label_agreement.csv"), index=False)

with open(os.path.join(RES, "data_checks.txt"), "w") as f:
    f.write("\n".join(checks) + "\n")

print("\n".join(checks))
print("\nOVERVIEW\n", pd.DataFrame(ov).to_string(index=False))
print("\nBY ELEMENT\n", ab.sort_values("n", ascending=False).to_string())
print("\nLOCAL/SUMMARY\n", ls_.to_string())
print("\nSTORY DV DISTRIBUTION\n", dist.T.to_string())
print("\nSECTIONS\n", sec.T.to_string())
print("\nREADABILITY\n", rd.T.to_string())
print("\nAGREEMENT\n", agree.T.to_string())
