# Causal cohesion and inferential question demand in FairytaleQA

Data, code and results for the article **"When the Text Says Why: Causal Cohesion and the Inferential Demand of Expert-Written Comprehension Questions in FairytaleQA"** (Md Abir Hossain, Institute of Education and Research, University of Chittagong).

The study asks whether the cohesion of a story section, measured with TAACO, predicts whether the comprehension questions written for that section are labelled *implicit* (answer must be inferred) or *explicit* (answer is stated) in the FairytaleQA corpus. Questions are compared with other questions from the same story in logistic mixed models.

**Main result.** Among questions of the same narrative element, sections with higher causal cohesion (TAACO's causal index) than the other sections of their story received fewer implicit questions (OR = 0.88 per within-story SD, 95% CI [0.83, 0.94], Holm-corrected *p* < .001); the result holds after adjustment for section position. Exploratory analyses show that the association comes from connectives such as *because* in the sentences that hold the answers to the section's questions; causal words in sentences that answer no question show no association, and cohesion adds little to out-of-sample prediction of the label. Referential overlap and semantic similarity (LSA) were not reliably associated with the label. Full results are in `04_results/`.

## Folder structure

| Folder | Contents |
|---|---|
| `01_analysis_plan/` | The written analysis plan (concept note v2, 13 December 2026) |
| `02_data_processed/` | Analysis-ready tables built from the FairytaleQA release: questions, sections, stories, readability, TAACO output, and the causal-word and answer-sentence files |
| `03_scripts/` | All analysis code, numbered in run order |
| `04_results/` | Every result reported in the article: descriptives, power simulation, models, sensitivity analyses, mechanism checks, further checks, tables and figures |

Key files:

- `02_data_processed/questions_master.csv` – one row per question (10,580), with labels, section links and flags
- `02_data_processed/sections_master.csv` – one row per section (4,095), with text and counts
- `02_data_processed/taaco_output/taaco_sections.csv` – all 168 TAACO indices for every section
- `04_results/models/confirmatory_within_story_slopes.csv` – the three confirmatory tests
- `04_results/tables/` and `04_results/figures/` – the article's tables and figures

## How to reproduce

1. **Get the raw data.** Download the FairytaleQA release from <https://github.com/uci-soe/FairytaleQAData> at commit `a24ddc17364666b7c13a425b9970c87368b03417` and place it at `01_data_raw/FairytaleQAData/`.
2. **Build the dataset:** `python 03_scripts/01_build_dataset.py 01_data_raw/FairytaleQAData . a24ddc17364666b7c13a425b9970c87368b03417` (Python 3.11, spaCy 3.8 with `en_core_web_sm` 3.8.0, pandas, pyphen 0.19.0). This also writes the TAACO input text files.
3. **Run TAACO** 2.1.3 (<https://github.com/LCR-ADS-Lab/TAACO>, commit `ae5340c`) from inside the TAACO folder: `python 02_run_taaco.py <input_folder> <output_csv>` for the three input folders. TAACO needs about 4.5 GB of memory per run.
4. **Run the analyses** in R 4.5.3 (lme4 2.0.6, glmmTMB 1.1.14, performance 0.20.0, DHARMa 0.5.1, dplyr, readr, MASS, splines):
   - `Rscript 03_scripts/03_models.R .` – main models (add `--permuted` to test the code on random outcomes)
   - `Rscript 03_scripts/04_power_simulation.R . 60` – power simulation
   - `Rscript 03_scripts/05_sensitivity.R .` – sensitivity and exploratory analyses
   - `Rscript 03_scripts/07_residual_diagnostics.R .` – residual checks and software versions
   - `python 03_scripts/09a_causal_lexicon_answer_sentence.py .` then `Rscript 03_scripts/09b_mechanism_models.R .` – which causal words carry the effect, and the answer-sentence check
   - `Rscript 03_scripts/10_further_checks.R .` and `python 03_scripts/10b_further_checks_descriptives.py .` – further exploratory checks: section position, sentences that answer no question, story-grouped cross-validation
5. **Tables and figures:** `python 03_scripts/06_tables.py .` and `python 03_scripts/08_figures.py .`

Scripts 03, 05 and 07 save fitted models to `.cache/` (not included). The power simulation takes about 30 minutes.

## Notes on the FairytaleQA release

- The release has 2,664 implicit questions (25.18%); the dataset paper reports 2,700 (25.52%). We use the release.
- One story file name differs in letter case from its metadata ("Snow-man"); story IDs are lower-cased.
- In "remarkable-rocket" two sections are both numbered 5; the second is kept as `s05b` with no questions.
- Eight question texts appear twice within their story; ten question ID numbers are used for two different questions.
- Seven questions labelled local link to more than one section, and 25 labelled summary link to one; analyses use the section links.

## Licences

- **Code** in `03_scripts/`: MIT licence (see `LICENSE`).
- **Data** in `02_data_processed/` is derived from FairytaleQA (Xu et al., 2022), which is released under the Apache License 2.0; the licence text is in `LICENSE-FairytaleQA-Apache-2.0.txt`. The stories are public-domain texts from Project Gutenberg.
- **TAACO** is not included; its output files are. TAACO is distributed by its authors under CC BY-NC-SA 4.0.

## Citation

If you use these materials, please cite the article (citation to be added on publication) and the FairytaleQA dataset:

Xu, Y., Wang, D., Yu, M., et al. (2022). Fantastic questions and where to find them: FairytaleQA – An authentic dataset for narrative comprehension. *Proceedings of ACL 2022*, 447–460. https://doi.org/10.18653/v1/2022.acl-long.34
