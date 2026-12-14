Research Concept Note (v2)

Does Lower Textual Cohesion Predict Inferential Question Demand? A Multilevel Analysis of Expert-Designed Comprehension Items in FairytaleQA

| **Item**    | **Detail**                                                                                                                                                                                                                            |
|-------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Author      | Abir Hossain                                                                                                                                                                                                                          |
| Affiliation | Institute of Education and Research (IER), University of Chittagong, Bangladesh                                                                                                                                                       |
| Study type  | Solo-author secondary computational analysis of an open text corpus                                                                                                                                                                   |
| Version     | v2, 13 December 2026 (replaces v1)                                                                                                                                                                                                    |
| Ethics      | Not human-subjects research: public-domain stories (Project Gutenberg) and expert-written questions; no learner data. Data released under Apache-2.0. An exemption note from IER will be obtained if the target journal asks for one. |

## Main changes from v1

- Unit of analysis moved from the story to the **section**, the text each question was written from; questions are nested in sections and stories, and within-story effects are separated from between-story effects.

- Readability control reduced to **FKGL alone** (FKGL is an exact linear function of its two components; R² = 1.000 in these data).

- **Narrative element** added as a covariate, and a sharp test of the causal-connective hypothesis (H3b) added; within-story slopes are the confirmatory core.

- New **RQ4** on global cohesion and multi-section questions; story-level model changed to a beta-binomial count model.

- Reverse cohesion effect corrected: it concerns prior **knowledge**, moderated by reading skill (O'Reilly & McNamara, 2007).

- All dataset facts verified against the official GitHub release; label reliability computed.

- Claims about the key studies (McNamara et al., 1996; McNamara & Kintsch, 1996; O'Reilly & McNamara, 2007; Ozuru et al., 2008) checked against their full texts.

- Power simulation added: the design detects a within-story effect of about OR = 0.90 per SD with 80% power.

# 1. Background and problem statement

Traditional readability formulas such as the Flesch–Kincaid Grade Level (FKGL; Kincaid et al., 1975 (not read in full)) estimate difficulty from word and sentence length. They ignore textual **cohesion**: the explicit cues, such as word overlap, connectives and semantic continuity, that link ideas across sentences (Graesser et al., 2004 (not read in full)). Cohesion, a property of the text, differs from coherence, the connectedness of the reader's mental representation (McNamara & Kintsch, 1996); this study measures cohesion. In the Construction–Integration model (Kintsch, 1988 (not read in full)), gaps in these cues must be filled by inference if the reader is to build a coherent situation model, and in narratives the bridging inferences that connect events, goals and causes are central to comprehension (Graesser et al., 1994 (not read in full)).

Formulas and cohesion can point in opposite directions. Adding cohesion usually lengthens sentences, so formulas rate a more cohesive text as harder. In O'Reilly and McNamara (2007), the high-cohesion version of a science text had a higher FKGL (10.5) than the low-cohesion original (9.2), although it made relations among ideas more explicit. Formulas can also miss a cohesion difference altogether. The original and revised history texts used by McNamara and Kintsch (1996) scored 13.48 and 13.42 on a battery of five readability formulas, although the revision repaired the coherence gaps and readers of the gappy original spent longer on each word, a sign of extra inferencing. A difficulty estimate built on surface features can therefore misstate how much inference a text demands.

Experimental research measures this inferential demand through question type. Text-based questions can be answered from a single sentence, whereas bridging-inference questions require the reader to link two or more sentences (McNamara et al., 1996; O'Reilly & McNamara, 2007). The cohesion manipulations in these studies match indices that TAACO computes: McNamara et al. (1996) raised local cohesion by adding connectives such as therefore and because, replacing pronouns with noun phrases and repeating words to increase argument overlap. In their example, removing therefore between a sentence saying that the blood cannot shed enough carbon dioxide and one saying that it turns purplish leaves a gap that only biological knowledge can bridge. Item-level work points the same way. Ozuru et al. (2008) coded 192 multiple-choice items of the Gates–MacGinitie Reading Tests as text-based, reworded, bridging or knowledge-based inference questions and modelled item difficulty from these codes and from passage features (propositions, sentence length, word frequency) in a two-level model of items nested in passages. Question type had at most a marginal effect on difficulty, and the test for older students held more inferential items (54 of 96, against 30 of 96 at grades 7–9). There, question type predicts difficulty, across 50 passages and without cohesion indices. Whether the cohesion of the passage segment an item is written from predicts the **kind** of item that skilled writers produce, literal or inferential, and whether it does so beyond surface readability, has not been tested.

FairytaleQA (Xu et al., 2022) makes this testable at scale: 10,580 questions written by trained annotators for 278 children's stories, each labelled explicit or implicit and linked to the exact section or sections it draws on. We frame the question as **text–item alignment**: do the inferential affordances of a text, indexed by its cohesion gaps, show up in the items written for it? The study makes no claim about item writers' intentions (Section 5.2).

# 2. Research questions and hypotheses

- **RQ1 (local cohesion).** For questions anchored in a single section, is lower local cohesion of that section associated with a higher probability that the question is implicit?

- **RQ2 (incremental validity).** Does local cohesion predict this probability beyond FKGL and section length?

- **RQ3 (dimensions).** Which dimension of local cohesion carries the association: referential overlap, semantic similarity or causal connectives?

- **RQ4 (global cohesion; exploratory).** For questions that draw on several sections, is lower between-section cohesion of the story associated with a higher probability that the question is implicit?

**Hypotheses.**

- **H1.** Within stories, questions on sections with lower local cohesion are more likely to be implicit (negative within-story slope).

- **H2.** Adding the within-story cohesion terms improves fit over a model with FKGL, log section length, narrative element and the between-story cohesion terms.

- **H3a.** Referential overlap and causal-connective incidence are negatively associated with implicit probability.

- **H3b.** Among causal-relationship questions (2,544 in the Model A sample), higher causal-connective incidence is associated with a lower probability of an implicit label, because an explicitly signalled causal link lets the answer be stated in the text.

- **H4 (exploratory).** Lower global cohesion is associated with a higher probability that multi-section questions are implicit.

# 3. Data

The data are the official FairytaleQA release on GitHub (uci-soe/FairytaleQAData, commit a24ddc1, Apache-2.0). The Hugging Face copy linked in v1 (keqianli/FairytaleQA) is a duplicate of WorkInTheDark/FairytaleQA and holds only the passage text attached to each question, without the complete section files or section numbers, so it is not used. Table 1 lists the facts this study relies on; values marked † were computed for this note from the release (script 01_build_dataset.py).

| **Feature**                          | **Value**                                                                                                                                                                                                                                                |
|--------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Size†                                | 278 stories; 4,095 sections; 10,580 questions                                                                                                                                                                                                            |
| Sections†                            | Mean 146.8 words (SD 62.6; range 12–446); 14.7 sections per story on average (range 2–60)                                                                                                                                                                |
| Question writers                     | Five annotators with B.A. degrees in education, psychology or cognitive science, trained for two weeks and supervised by three literacy-education experts; every QA pair cross-checked by a second annotator, 10% checked by an expert (Xu et al., 2022) |
| Protocol                             | Sections of 100–300 words at natural story breaks; about 2–3 questions per section; instruction to cover seven narrative elements and both explicit and implicit questions (Xu et al., 2022)                                                             |
| Implicit questions†                  | 2,664 of 10,580 (25.18%) in the release; the paper reports 2,700 (25.52%). This study uses the release labels                                                                                                                                            |
| Section links†                       | 9,619 questions linked to one section; 961 linked to several (61.08% implicit)                                                                                                                                                                           |
| Implicit share by narrative element† | Setting 0.95%; character 5.12%; action 10.74%; outcome resolution 13.39%; causal relationship 43.08%; prediction 51.13%; feeling 57.91%                                                                                                                  |
| Story-level implicit share†          | Mean 0.236 (SD 0.097), range 0–0.545; 6 stories have no implicit question; 5–161 questions per story (median 25)                                                                                                                                         |
| Label reliability†                   | Cohen's κ = .657 (87.1% agreement) on 2,032 double-labelled validation and test questions; κ = .659 on all 2,573 double-labelled questions (74 stories)                                                                                                  |
| Selection                            | Stories at 10th-grade level or above were excluded with textstat (Xu et al., 2022): readability has a restricted range. Story FKGL here†: M = 6.38, SD = 1.89, range 0.14–12.05                                                                          |
| Source texts                         | Classic tales from Project Gutenberg in 15 collections (e.g., Grimm, Andersen, Norwegian, Chinese, Japanese), mostly English translations or retellings                                                                                                  |

**Table 1.** Verified characteristics of FairytaleQA. † Computed from the release for this note.

**Data hygiene.** One story file is capitalised (Snow-man) and is matched to the metadata by a case-insensitive id. Eight question texts are duplicated within their story (one pair with conflicting labels) and are flagged. Seven questions labelled local are linked to more than one section and 25 labelled summary are linked to one; analyses use the section links, with the labels as a sensitivity check. One second-annotator label reads "doubt" and is excluded from the agreement analysis. In one story (remarkable-rocket) two different sections are both numbered 5; questions can only point to the first, so the second is kept as a separate section (5b) with no questions.

# 4. Method

## 4.1 Corpus preparation

Story texts are taken from the release's section files with original paragraph breaks preserved. Three plain-text sets are built: (a) one file per section, for local cohesion; (b) one file per story with each section as one paragraph, for global cohesion (primary, because sections are human-defined units at natural story breaks and the units to which questions are linked); and (c) one file per story with the original paragraphs, as a sensitivity check.

## 4.2 Cohesion measurement

Cohesion is measured with TAACO 2.1.3, the official Python 3 release (github.com/LCR-ADS-Lab/TAACO, commit ae5340c), using spaCy en_core_web_sm 3.8.0. TAACO 2.1 re-implements TAACO 2.0 (Crossley et al., 2019 (not read in full)) with spaCy in place of Stanford CoreNLP, so its output differs slightly from version 2.0.4; the version is reported for this reason. All 168 indices are computed, but confirmatory analyses use only the pre-specified indices in Table 2.

| **Dimension (level)**                  | **TAACO indices**                                        | **Use**                               |
|----------------------------------------|----------------------------------------------------------|---------------------------------------|
| Local referential (section)            | adjacent_overlap_cw_sent; adjacent_overlap_argument_sent | Composite (mean of z-scores); RQ1–RQ3 |
| Local semantic (section)               | lsa_1_all_sent                                           | RQ1–RQ3                               |
| Local causal connectives (section)     | all_causal                                               | RQ3, H3a, H3b                         |
| Other connectives (section)            | all_temporal; all_additive; all_logical                  | Exploratory                           |
| Global (story; sections as paragraphs) | adjacent_overlap_cw_para; lsa_1_all_para                 | Composite; RQ4                        |
| Word2vec (both levels)                 | word2vec_1_all_sent; word2vec_1_all_para                 | Sensitivity only                      |

**Table 2.** Pre-specified cohesion indices.

TAACO's semantic spaces (LSA, LDA, word2vec) were built from newspaper and magazine text in the Corpus of Contemporary American English, a register far from nineteenth-century tales. This is reported as a measurement limitation, and robustness is checked with the purely lexical indices. Word2vec indices are kept out of the primary predictors because, in predictor-only checks made before any model of question type was fitted, they correlated weakly with the other indices (r = .27 with LSA at section level; r = .28 with content-word overlap at story level); the composites that are kept combine indices that correlate r = .55 (referential) and r = .64 (global).

## 4.3 Surface readability

FKGL is computed with sentences segmented by the same spaCy model and syllables counted with pyphen (en_US). Because FKGL is an exact linear function of words per sentence and syllables per word (R² = 1.000 in these data), models include FKGL only, and the two components replace FKGL in a sensitivity model. Section or story length enters as log word count.

## 4.4 Statistical models

Models are fitted in R (lme4, glmmTMB, performance, DHARMa) with continuous predictors standardized. Non-significant confirmatory slopes are tested for equivalence against a smallest effect of interest of OR = 0.90 / 1.11 per SD.

**Model A (RQ1–RQ3).** Questions linked to a single section with at least two sentences (9,601 questions in 3,384 sections of 278 stories): logit P(implicit) = narrative element + FKGL + log length + cohesion(within) + cohesion(between) + (1 \| story) + (1 \| story:section). Each section-level cohesion score is split into its story mean (between) and the section's deviation from that mean (within). The within-story slope is the primary estimate: comparing sections of the same story holds constant everything that varies between stories, including collection, translator and story length, and, to the extent that each story's questions came from one annotator, the annotator's personal style. H2 is tested by a likelihood-ratio test of the three within-story terms (the between-story terms are in both models), with AIC, BIC and marginal and conditional R². RQ3 uses one model per dimension. H3b refits Model A on the 2,544 causal-relationship questions in this sample with all_causal as the cohesion term.

**Model B (RQ4, exploratory).** 961 multi-section questions: logit P(implicit) = narrative element + story FKGL + log story length + global cohesion + (1 \| story).

**Model C (story level).** A beta-binomial model (glmmTMB) of implicit and explicit counts per story (278 stories) on mean local cohesion, global cohesion, FKGL and log length. Counts are modelled directly because six stories have no implicit question, which rules out beta regression on proportions.

**Multiplicity.** Holm correction across the three confirmatory within-story slopes (family-wise α = .05); H2 and H3b are each tested at α = .05.

**Sensitivity analyses (pre-specified).**

1.  Narrative element removed (total association).

2.  Only questions on which both annotators agree.

3.  Duplicated questions removed.

4.  Local/summary labels used instead of section links.

5.  FKGL components instead of FKGL.

6.  Original-paragraph version of global cohesion.

7.  Collection entered as a fixed effect.

8.  Sections under 50 words removed.

9.  Lexical indices only (no LSA or word2vec).

10. Word2vec indices added to the semantic and global measures.

**Power and diagnostics.** A simulation-based sensitivity analysis was run before the main models on the real Sample A design (real stories, sections, narrative-element labels and predictor values), using outcomes simulated from a model that contains only narrative element and story clustering, so no cohesion or readability association was examined. At α = .05/3, power for the within-story slope was .80 at OR = 0.90 per SD and .98 at OR = 0.88, falling to .55 at OR = 0.92 (60 simulations per effect size). The design therefore detects an effect of about OR = 0.90 per SD, the smallest effect of interest used for the equivalence tests. Diagnostics: VIF below 5 among fixed effects, convergence checks, DHARMa simulated residuals, and a separation check for the setting category (0.95% implicit), which is merged with character if estimates do not converge.

## 4.5 Planned and exploratory analyses

The analyses in Sections 4.2–4.4, including the indices, models, covariates and sensitivity analyses, are fixed in this note before the main models are run. Analyses added later, and RQ4, are reported as exploratory. The study is not preregistered, and the manuscript will say so, as the transparency guidelines of Discourse Processes ask authors to state.

# 5. Theoretical boundaries and limitations

**5.1 Reader characteristics.** The reverse cohesion effect is the finding that high-knowledge readers can learn more from low-cohesion text. In McNamara et al. (1996), junior-high students (aged 10–15) who knew more about the heart answered bridging-inference and problem-solving questions better after a minimally coherent text, whereas students who knew less did better with the fully coherent version; on text-based questions both groups tended, non-significantly, to do better with the coherent text. McNamara and Kintsch (1996) replicated the pattern with adults and a history text, but only with open-ended questions: asked as multiple-choice items, the same bridging questions behaved like text-based ones, because the options let readers recognise the answer. FairytaleQA questions are open-ended, the format in which these differences appear. The effect also depends on reading skill. O'Reilly and McNamara (2007) found the benefit of low cohesion only among less-skilled, high-knowledge readers; skilled high-knowledge readers did better with the high-cohesion text, and low-knowledge readers gained from high cohesion on bridging-inference questions (see also Voss & Silfies, 1996 (not read in full)). FairytaleQA has no reader data, so this study makes no claim about learner performance. It concerns how the inferential demand built into items aligns with text features; whether implicit items on low-cohesion sections are harder, and for which readers, is a question for follow-up behavioural work that measures knowledge and skill.

**5.2 Label definition.** A question is implicit when its answer cannot be found directly in the text. An association between low cohesion and implicit labels may therefore reflect what the text states rather than writers adapting items to cohesion. This is treated as part of the construct (text–item alignment), tested directly in H3b, and not interpreted as writer intent. A further limit follows from McNamara and Kintsch (1996): a bridging question taps the situation model only to the extent that linking the segments needs world knowledge. The implicit label does not separate questions bridged by the text from questions bridged by knowledge, so the study cannot tell the two apart.

**5.3 Item-writer effects.** Annotator identity is not released, and the dataset paper does not say whether one annotator wrote all questions for a story. Within-story estimates are protected against writer differences between stories, but not against differences or drift within a story.

**5.4 Range restriction.** Stories at 10th-grade level or above were excluded, so comparisons between cohesion and FKGL apply only to texts in the K–8 range.

**5.5 Measurement.** Semantic spaces trained on modern text and archaic or translated language add noise; label reliability is substantial but imperfect (κ ≈ .66). Both attenuate associations.

**5.6 Generalisation.** English classic tales and one question-writing protocol; implications for other genres and item banks are hypotheses for further work.

# 6. Open science, venues and timeline

- **Open materials.** Data, scripts, TAACO output and results will be posted on GitHub and archived with a DOI (Zenodo or OSF); the original data are cited and redistributed under Apache-2.0.

- **AI-assistance disclosure.** Use of AI tools for code and drafting will be disclosed as each target journal requires.

- **Pre-submission feedback.** Preliminary results will be submitted to the annual meeting of the Society for Text & Discourse.

- **Target journals.** Discourse Processes; Reading and Writing; Journal of Research in Reading. Behavior Research Methods is dropped because the study is substantive rather than a methods contribution.

| **When**           | **Work**                                                                                                                                                                              |
|--------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Done (13 Dec 2026) | Data download and processing; readability; TAACO indices for sections and both story versions; label agreement; power simulation; model script tested on random data; concept note v2 |
| Days 1–2           | Models A, B and C; H3b                                                                                                                                                                |
| Week 1             | Sensitivity analyses; figures                                                                                                                                                         |
| Week 2             | Introduction and Method                                                                                                                                                               |
| Week 3             | Results and Discussion                                                                                                                                                                |
| Week 4             | Internal review; Society for Text & Discourse abstract; repository packaging; submission                                                                                              |

**Table 3.** Timeline.

# References

Crossley, S. A., Kyle, K., & Dascalu, M. (2019). The Tool for the Automatic Analysis of Cohesion 2.0: Integrating semantic similarity and text overlap. *Behavior Research Methods, 51*(1), 14–27. https://doi.org/10.3758/s13428-018-1142-4 (not read in full)

Graesser, A. C., McNamara, D. S., Louwerse, M. M., & Cai, Z. (2004). Coh-Metrix: Analysis of text on cohesion and language. *Behavior Research Methods, Instruments, & Computers, 36*(2), 193–202. https://doi.org/10.3758/BF03195564 (not read in full)

Graesser, A. C., Singer, M., & Trabasso, T. (1994). Constructing inferences during narrative text comprehension. *Psychological Review, 101*(3), 371–395. https://doi.org/10.1037/0033-295X.101.3.371 (not read in full)

Kincaid, J. P., Fishburne, R. P., Rogers, R. L., & Chissom, B. S. (1975). *Derivation of new readability formulas (Automated Readability Index, Fog Count and Flesch Reading Ease Formula) for Navy enlisted personnel* (Research Branch Report 8-75). Naval Technical Training Command. https://doi.org/10.21236/ADA006655 (not read in full)

Kintsch, W. (1988). The role of knowledge in discourse comprehension: A construction-integration model. *Psychological Review, 95*(2), 163–182. https://doi.org/10.1037/0033-295X.95.2.163 (not read in full)

McNamara, D. S., Kintsch, E., Songer, N. B., & Kintsch, W. (1996). Are good texts always better? Interactions of text coherence, background knowledge, and levels of understanding in learning from text. *Cognition and Instruction, 14*(1), 1–43. https://doi.org/10.1207/s1532690xci1401_1 \[read as the accepted manuscript, ICS Technical Report 93-04; check page numbers against the published version\]

McNamara, D. S., & Kintsch, W. (1996). Learning from texts: Effects of prior knowledge and text coherence. *Discourse Processes, 22*(3), 247–288. https://doi.org/10.1080/01638539609544975

O'Reilly, T., & McNamara, D. S. (2007). Reversing the reverse cohesion effect: Good texts can be better for strategic, high-knowledge readers. *Discourse Processes, 43*(2), 121–152. https://doi.org/10.1080/01638530709336895

Ozuru, Y., Rowe, M., O'Reilly, T., & McNamara, D. S. (2008). Where's the difficulty in standardized reading tests: The passage or the question? *Behavior Research Methods, 40*(4), 1001–1015. https://doi.org/10.3758/BRM.40.4.1001

Voss, J. F., & Silfies, L. N. (1996). Learning from history text: The interaction of knowledge and comprehension skill with text structure. *Cognition and Instruction, 14*(1), 45–68. https://doi.org/10.1207/s1532690xci1401_2 (not read in full)

Xu, Y., Wang, D., Yu, M., Ritchie, D., Yao, B., Wu, T., Zhang, Z., Li, T. J.-J., Bradford, N., Sun, B., Hoang, T. B., Sang, Y., Hou, Y., Ma, X., Yang, D., Peng, N., Yu, Z., & Warschauer, M. (2022). Fantastic questions and where to find them: FairytaleQA – An authentic dataset for narrative comprehension. In *Proceedings of the 60th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 447–460). https://doi.org/10.18653/v1/2022.acl-long.34

*Note.* "(not read in full)": the claim attributed to this source was checked against its abstract or record only; read the full text before submission. All DOIs were resolved against Crossref on 13 December 2026.
