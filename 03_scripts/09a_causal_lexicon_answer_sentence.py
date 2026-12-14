"""09a_causal_lexicon_answer_sentence.py

Splits TAACO's all_causal word list into three groups and finds, for each question, the section sentence that best
matches its answer. Tokenization and counting copy TAACO 2.1.3 (TAACOnoGUI.py): paragraphs are lines, spaCy
en_core_web_sm tokens whose tag is not punctuation, lower-cased raw words, and each list item is counted as a
space-delimited n-gram in the word sequence.

Usage: python 09a_causal_lexicon_answer_sentence.py <study_folder>
Output: 02_data_processed/mechanism/section_causal_groups.csv, question_answer_sentence.csv
"""
import sys
from pathlib import Path

import pandas as pd
import spacy

S = Path(sys.argv[1])
P = S / "02_data_processed"
OUT = P / "mechanism"
OUT.mkdir(exist_ok=True)

# TAACO 2.1.3 all_causal list (TAACOnoGUI.py, line 1211), split into three groups
CONNECTIVE = ["because", "so", "therefore", "thus", "hence", "consequently", "due to"]
VERB_NOUN = ["arise", "arises", "arising", "arose", "cause", "caused", "causes", "causing", "condition", "conditions",
             "consequence", "consequences", "consequent", "enable", "enabled", "enables", "enabling", "made", "make",
             "makes", "making", "result", "results"]
OTHER = ["although", "though", "nevertheless", "nonetheless", "unless", "only if", "provided that", "whenever",
         "even then", "follow that", "follow the", "follow this", "followed that", "followed the", "followed this",
         "following that", "follows the", "follows this"]
TAACO_ALL = ["although", "arise", "arises", "arising", "arose", "because", "cause", "caused", "causes", "causing",
             "condition", "conditions", "consequence", "consequences", "consequent", "consequently", "due to", "enable",
             "enabled", "enables", "enabling", "even then", "follow that", "follow the", "follow this", "followed that",
             "followed the", "followed this", "following that", "follows the", "follows this", "hence", "made", "make",
             "makes", "making", "nevertheless", "nonetheless", "only if", "provided that", "result", "results", "so",
             "therefore", "though", "thus", "unless", "whenever"]
assert sorted(CONNECTIVE + VERB_NOUN + OTHER) == sorted(TAACO_ALL), "groups do not reproduce the TAACO list"
PUNCT = set("' . , ? ! ) ( % / - _ -LRB- -RRB- SYM : ; _SP".split(" ") + ['"'])
CONTENT = {"NOUN", "PROPN", "VERB", "ADJ", "ADV"}
nlp = spacy.load("en_core_web_sm")


def para_split(t):
    t = t.replace("﻿", "").replace("\xa0", " ").replace("\t", " ")
    while "  " in t:
        t = t.replace("  ", " ")
    while "\n \n" in t:
        t = t.replace("\n \n", "\n")
    while "\n\n" in t:
        t = t.replace("\n\n", "\n")
    return t.strip("\n").split("\n")


def count(words, items):
    text = " " + " ".join(words) + " "
    return sum(text.count(" " + i + " ") for i in items)


def content_lemmas(span):
    return {t.lemma_.lower() for t in span if t.pos_ in CONTENT and not t.is_stop and t.tag_ not in PUNCT}


sec_rows, sent_store = [], {}
files = sorted((P / "taaco_input" / "sections").glob("*.txt"))
for k, f in enumerate(files):
    uid = f.stem
    words, sents = [], []
    for para in para_split(f.read_text(errors="ignore")):
        doc = nlp(para)
        for s in doc.sents:
            w = [t.text.lower() for t in s if t.tag_ not in PUNCT]
            if w:
                sents.append((w, content_lemmas(s)))
                words += w
    sent_store[uid] = sents
    sec_rows.append(dict(section_uid=uid, nwords=len(words), n_conn=count(words, CONNECTIVE),
                         n_verbnoun=count(words, VERB_NOUN), n_other=count(words, OTHER),
                         n_because=count(words, ["because"]), n_so=count(words, ["so"])))
    if k % 500 == 0:
        print("sections", k, flush=True)
sec = pd.DataFrame(sec_rows)
sec["n_all"] = sec.n_conn + sec.n_verbnoun + sec.n_other
sec.to_csv(OUT / "section_causal_groups.csv", index=False)

# check against TAACO's own index
T = pd.read_csv(P / "taaco_output/taaco_sections.csv")
T["section_uid"] = T.Filename.str.replace(r"\.txt$", "", regex=True)
chk = sec.merge(T[["section_uid", "all_causal"]], on="section_uid")
chk["mine"] = chk.n_all / chk.nwords
print("sections:", len(chk), " r with TAACO all_causal:", round(chk.mine.corr(chk.all_causal), 5),
      " exact (|diff| < 1e-9):", round(((chk.mine - chk.all_causal).abs() < 1e-9).mean(), 4))

# answer sentence: the section sentence with the highest share of the answer's content lemmas (ties: shorter sentence)
Q = pd.read_csv(P / "questions_master.csv")
A = Q[Q.n_cor_sections == 1].copy()
A["section_uid"] = A.story_id + "__s" + A.cor_sections.astype(int).map("{:02d}".format)
rows = []
for r, doc in zip(A.itertuples(), nlp.pipe(A.answer1.fillna("").astype(str), batch_size=256)):
    sents = sent_store.get(r.section_uid, [])
    al = content_lemmas(doc)
    best, bscore = None, -1.0
    for i, (w, cl) in enumerate(sents):
        sc = len(al & cl) / len(al) if al else 0.0
        if sc > bscore or (sc == bscore and best is not None and len(w) < len(sents[best][0])):
            best, bscore = i, sc
    w = sents[best][0] if best is not None else []
    rows.append(dict(qrow=r.Index, q_uid=r.q_uid, section_uid=r.section_uid, ans_sent_idx=best, answer_content_lemmas=len(al),
                     match_share=bscore if best is not None else None, ans_sent_words=len(w),
                     ans_sent_conn=count(w, CONNECTIVE), ans_sent_all=count(w, CONNECTIVE + VERB_NOUN + OTHER)))
qa = pd.DataFrame(rows)
# sentence-level counts, for measures that leave out the sentences that hold any question's answer
srows = [dict(section_uid=u, sent_idx=i, words=len(w), n_conn=count(w, CONNECTIVE), n_all=count(w, CONNECTIVE + VERB_NOUN + OTHER))
         for u, sents in sent_store.items() for i, (w, cl) in enumerate(sents)]
pd.DataFrame(srows).to_csv(OUT / "section_sentences.csv", index=False)
qa.to_csv(OUT / "question_answer_sentence.csv", index=False)
print("questions:", len(qa), " median match share:", qa.match_share.median())
