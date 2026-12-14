# 10_further_checks.R
# Further exploratory checks (same Sample A, covariates and random effects as 03_models.R):
#   1. Section position in the story as an added covariate (linear + quadratic).
#   2. Causal cohesion in sentences that hold no question's answer (answer-matching independent of the focal label).
#   3. Out-of-sample prediction: story-grouped 10-fold cross-validation, 5 repeats (AUC, log-loss, Brier score).
#   4. Raw-unit size of one within-story SD of causal cohesion.
# Usage: Rscript 10_further_checks.R <study_folder>
# Output: 04_results/further_checks/

args <- commandArgs(trailingOnly = TRUE); study <- args[1]
suppressPackageStartupMessages({ library(lme4); library(dplyr); library(readr) })
set.seed(20261214)
P <- file.path(study, "02_data_processed"); out <- file.path(study, "04_results", "further_checks")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
z  <- function(x) (x - mean(x, na.rm = TRUE)) / sd(x, na.rm = TRUE)
rd <- function(f) read_csv(file.path(P, f), show_col_types = FALSE)
Q <- rd("questions_master.csv"); RS <- rd("readability_sections.csv"); SM <- rd("sections_master.csv")
TS <- rd("taaco_output/taaco_sections.csv") %>% mutate(section_uid = sub("\\.txt$", "", Filename))
QA <- rd("mechanism/question_answer_sentence.csv"); SS <- rd("mechanism/section_sentences.csv")

# ---- Sample A, as in 03_models.R
Q$qrow <- seq_len(nrow(Q)) - 1
A0 <- Q %>% filter(n_cor_sections == 1) %>%
  mutate(section = as.integer(cor_sections), section_uid = sprintf("%s__s%02d", story_id, section))
pos <- SM %>% group_by(story_id) %>% mutate(rel_pos = (order - 1) / pmax(max(order) - 1, 1)) %>% ungroup() %>%
  select(section_uid, rel_pos)
# sentences that are the answer sentence of any single-section question in the section
ans_sets <- QA %>% filter(!is.na(ans_sent_idx)) %>% distinct(section_uid, sent_idx = ans_sent_idx) %>% mutate(is_answer = 1)
nonans <- SS %>% left_join(ans_sets, by = c("section_uid", "sent_idx")) %>% filter(is.na(is_answer)) %>%
  group_by(section_uid) %>% summarise(na_words = sum(words), na_all = sum(n_all), na_conn = sum(n_conn), .groups = "drop") %>%
  filter(na_words > 0) %>% mutate(nonans = na_all / na_words, nonans_conn = na_conn / na_words)
sec <- RS %>% filter(n_sentences >= 2, section_uid %in% A0$section_uid) %>%
  select(section_uid, story_id, fkgl, n_words) %>%
  left_join(TS %>% select(section_uid, adjacent_overlap_cw_sent, adjacent_overlap_argument_sent, lsa_1_all_sent, all_causal), by = "section_uid") %>%
  left_join(pos, by = "section_uid") %>%
  mutate(ref = (z(adjacent_overlap_cw_sent) + z(adjacent_overlap_argument_sent)) / 2, sem = z(lsa_1_all_sent), cau = all_causal)
wb <- function(d, v) {
  d %>% group_by(story_id) %>%
    mutate(!!paste0(v, "_raw_w") := .data[[v]] - mean(.data[[v]]), !!paste0(v, "_b") := mean(.data[[v]])) %>% ungroup() %>%
    mutate(!!paste0(v, "_w") := .data[[paste0(v, "_raw_w")]] / sd(.data[[paste0(v, "_raw_w")]]),
           !!paste0(v, "_b") := .data[[paste0(v, "_b")]] / sd(.data[[paste0(v, "_b")]]))
}
for (v in c("ref", "sem", "cau")) sec <- wb(sec, v)
A <- A0 %>% inner_join(sec %>% select(-story_id), by = "section_uid") %>%
  mutate(element = relevel(factor(attribute1), ref = "action"), fkgl_z = z(fkgl), logw_z = z(log(n_words)),
         pos_z = z(rel_pos), pos_z2 = pos_z^2)
stopifnot(nrow(A) == 9601)
ctrl <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
base <- "element + fkgl_z + logw_z"
fit <- function(rhs, data = A) glmer(as.formula(paste("implicit ~", rhs, "+ (1 | story_id)")), data = data, family = binomial, control = ctrl)
get <- function(m, term, label) { s <- summary(m)$coefficients[term, ]
  data.frame(analysis = label, term = term, n = nobs(m), OR = exp(s[[1]]), OR_lo = exp(s[[1]] - 1.96 * s[[2]]),
             OR_hi = exp(s[[1]] + 1.96 * s[[2]]), p = s[[4]]) }

# ---- 1. section position
R1 <- bind_rows(
  get(fit(paste(base, "+ pos_z + pos_z2 + ref_w + ref_b")), "ref_w", "Referential overlap, position-adjusted"),
  get(fit(paste(base, "+ pos_z + pos_z2 + sem_w + sem_b")), "sem_w", "Semantic similarity (LSA), position-adjusted"),
  get(fit(paste(base, "+ pos_z + pos_z2 + cau_w + cau_b")), "cau_w", "Causal cohesion, position-adjusted"),
  get(fit("fkgl_z + logw_z + pos_z + pos_z2 + cau_w + cau_b", filter(A, attribute1 == "causal relationship")), "cau_w",
      "Causal cohesion, causal-relationship questions, position-adjusted"))
mpos <- fit(paste(base, "+ pos_z + pos_z2 + cau_w + cau_b"))
R1 <- bind_rows(R1, get(mpos, "pos_z", "Section position (linear term)"), get(mpos, "pos_z2", "Section position (quadratic term)"))
write_csv(R1, file.path(out, "section_position.csv"))

# ---- 2. causal cohesion in sentences that hold no question's answer
An <- A %>% inner_join(nonans, by = "section_uid")
secn <- An %>% distinct(section_uid, story_id, nonans, nonans_conn)
for (v in c("nonans", "nonans_conn")) secn <- wb(secn, v)
An <- An %>% select(-nonans, -nonans_conn) %>% inner_join(secn %>% select(-story_id), by = "section_uid")
R2 <- bind_rows(
  get(fit(paste(base, "+ nonans_w + nonans_b"), An), "nonans_w", "Causal cohesion outside every answer sentence"),
  get(fit(paste(base, "+ nonans_conn_w + nonans_conn_b"), An), "nonans_conn_w", "Causal connectives outside every answer sentence"),
  get(fit(paste(base, "+ cau_w + cau_b"), An), "cau_w", "Causal cohesion, whole section (same questions)")) %>%
  mutate(sections = n_distinct(An$section_uid))
write_csv(R2, file.path(out, "non_answer_sentences.csv"))

# ---- 3. out-of-sample prediction (story-grouped cross-validation; logistic regression without random effects,
#         because a new story has no estimated intercept)
auc <- function(y, p) { r <- rank(p); n1 <- sum(y == 1); n0 <- sum(y == 0); (sum(r[y == 1]) - n1 * (n1 + 1) / 2) / (n1 * n0) }
forms <- c(baseline = paste("implicit ~", base),
           plus_causal = paste("implicit ~", base, "+ cau_w + cau_b"),
           plus_all_cohesion = paste("implicit ~", base, "+ ref_w + ref_b + sem_w + sem_b + cau_w + cau_b"),
           cohesion_and_readability_only = "implicit ~ fkgl_z + logw_z + ref_w + ref_b + sem_w + sem_b + cau_w + cau_b")
stories <- unique(A$story_id); cv <- list()
for (rep in 1:5) {
  fold <- setNames(sample(rep(1:10, length.out = length(stories))), stories)
  oof <- matrix(NA, nrow(A), length(forms), dimnames = list(NULL, names(forms)))
  for (k in 1:10) {
    tr <- fold[A$story_id] != k
    for (f in names(forms)) {
      m <- glm(as.formula(forms[[f]]), data = A[tr, ], family = binomial)
      oof[!tr, f] <- predict(m, newdata = A[!tr, ], type = "response")
    }
  }
  y <- A$implicit
  cv[[rep]] <- data.frame(rep = rep, model = names(forms),
                          AUC = apply(oof, 2, function(p) auc(y, p)),
                          log_loss = apply(oof, 2, function(p) -mean(y * log(p) + (1 - y) * log(1 - p))),
                          brier = apply(oof, 2, function(p) mean((y - p)^2)))
}
CV <- bind_rows(cv)
CVs <- CV %>% group_by(model) %>% summarise(AUC_mean = mean(AUC), AUC_min = min(AUC), AUC_max = max(AUC), log_loss = mean(log_loss), brier = mean(brier), .groups = "drop")
dif <- CV %>% group_by(rep) %>% summarise(dAUC_causal = AUC[model == "plus_causal"] - AUC[model == "baseline"],
                                          dAUC_all = AUC[model == "plus_all_cohesion"] - AUC[model == "baseline"],
                                          dLL_causal = log_loss[model == "plus_causal"] - log_loss[model == "baseline"],
                                          dLL_all = log_loss[model == "plus_all_cohesion"] - log_loss[model == "baseline"], .groups = "drop")
write_csv(CV, file.path(out, "cross_validation_by_repeat.csv"))
write_csv(CVs, file.path(out, "cross_validation_summary.csv"))
write_csv(dif, file.path(out, "cross_validation_differences.csv"))

# ---- 4. raw units
raw <- data.frame(mean_causal_per_100_words = 100 * mean(sec$cau), sd_within_story_per_100_words = 100 * sd(sec$cau_raw_w),
                  sd_between_story_means_per_100_words = 100 * sd(tapply(sec$cau, sec$story_id, mean)),
                  sections = nrow(sec))
write_csv(raw, file.path(out, "causal_cohesion_raw_units.csv"))

options(width = 200)
print(R1, digits = 3); print(R2, digits = 3); print(as.data.frame(CVs), digits = 4); print(as.data.frame(dif), digits = 3); print(raw, digits = 3)
