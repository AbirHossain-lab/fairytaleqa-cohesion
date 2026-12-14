"""10b_further_checks_descriptives.py - how much of each Sample A section lies outside the answer sentences of its questions.

Usage: python 10b_further_checks_descriptives.py <study_folder>
Output: 04_results/further_checks/non_answer_descriptives.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(sys.argv[1]); P = S / "02_data_processed"; OUT = S / "04_results" / "further_checks"
OUT.mkdir(parents=True, exist_ok=True)
SS = pd.read_csv(P / "mechanism/section_sentences.csv"); QA = pd.read_csv(P / "mechanism/question_answer_sentence.csv")
RS = pd.read_csv(P / "readability_sections.csv")
Q = pd.read_csv(P / "questions_master.csv"); Q["qrow"] = np.arange(len(Q))
A = Q[Q.n_cor_sections == 1].copy()
A["section_uid"] = A.story_id + "__s" + A.cor_sections.astype(int).map("{:02d}".format)
secs = set(A.section_uid) & set(RS.loc[RS.n_sentences >= 2, "section_uid"])
ss = SS[SS.section_uid.isin(secs)]
ans = QA[QA.section_uid.isin(secs) & QA.ans_sent_idx.notna()].drop_duplicates(["section_uid", "ans_sent_idx"])
m = ss.merge(ans[["section_uid", "ans_sent_idx"]].rename(columns={"ans_sent_idx": "sent_idx"}).assign(is_ans=1),
             on=["section_uid", "sent_idx"], how="left")
m["is_ans"] = m.is_ans.fillna(0)
m["w_ans"] = m.words * m.is_ans; m["c_ans"] = m.n_conn * m.is_ans
g = m.groupby("section_uid").agg(words=("words", "sum"), w_ans=("w_ans", "sum"), n_sent=("sent_idx", "size"),
                                 n_ans=("is_ans", "sum"), conn=("n_conn", "sum"), c_ans=("c_ans", "sum"))
keep = g[g.n_sent > g.n_ans]
res = pd.DataFrame([{
    "sections": len(g), "sections_with_non_answer_sentence": len(keep),
    "mean_sentences": g.n_sent.mean(), "mean_answer_sentences": g.n_ans.mean(),
    "share_words_outside_answer_sentences": (1 - keep.w_ans / keep.words).mean(),
    "share_connectives_outside_answer_sentences": 1 - keep.c_ans.sum() / keep.conn.sum(),
}])
res.to_csv(OUT / "non_answer_descriptives.csv", index=False)
print(res.T)
