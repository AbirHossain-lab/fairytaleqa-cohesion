# 05_sensitivity.R
# Sensitivity analyses (concept note, Section 4.4, list 1-10) and labelled exploratory analyses.
# Data preparation is identical to 03_models.R.
# Usage: Rscript 05_sensitivity.R <study_folder> [--permuted]
# Output: 04_results/sensitivity/ (or 04_results/sensitivity_PERMUTED_CODE_TEST/)

args <- commandArgs(trailingOnly = TRUE)
study <- args[1]; permuted <- "--permuted" %in% args
suppressPackageStartupMessages({ library(lme4); library(dplyr); library(readr) })
set.seed(20261213)
P <- file.path(study, "02_data_processed")
out <- file.path(study, "04_results", if (permuted) "sensitivity_PERMUTED_CODE_TEST" else "sensitivity")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
z  <- function(x) (x - mean(x, na.rm = TRUE)) / sd(x, na.rm = TRUE)
rd <- function(f) read_csv(file.path(P, f), show_col_types = FALSE)
Q  <- rd("questions_master.csv"); RS <- rd("readability_sections.csv"); RT <- rd("readability_stories.csv")
TS <- rd("taaco_output/taaco_sections.csv") %>% mutate(section_uid = sub("\\.txt$", "", Filename))
TG <- rd("taaco_output/taaco_stories_sectionpara.csv") %>% mutate(story_id = sub("\\.txt$", "", Filename))
TO <- rd("taaco_output/taaco_stories_origpara.csv") %>% mutate(story_id = sub("\\.txt$", "", Filename))

# ------------------------------------------------------------------ same preparation as 03_models.R
A0 <- Q %>% filter(n_cor_sections == 1) %>%
  mutate(section = as.integer(cor_sections), section_uid = sprintf("%s__s%02d", story_id, section))
sec <- RS %>% filter(n_sentences >= 2, section_uid %in% A0$section_uid) %>%
  select(section_uid, story_id, fkgl, n_words, words_per_sentence, syllables_per_word) %>%
  left_join(TS %>% select(section_uid, adjacent_overlap_cw_sent, adjacent_overlap_argument_sent, lsa_1_all_sent,
                          word2vec_1_all_sent, all_causal, all_temporal, all_additive, all_logical), by = "section_uid") %>%
  mutate(ref = (z(adjacent_overlap_cw_sent) + z(adjacent_overlap_argument_sent)) / 2,
         sem = z(lsa_1_all_sent), cau = all_causal,
         sem2 = (z(lsa_1_all_sent) + z(word2vec_1_all_sent)) / 2,
         tem = all_temporal, add = all_additive, log = all_logical)
wb <- function(d, v) {
  d %>% group_by(story_id) %>%
    mutate(!!paste0(v, "_b") := mean(.data[[v]]), !!paste0(v, "_w") := .data[[v]] - mean(.data[[v]])) %>% ungroup() %>%
    mutate(!!paste0(v, "_b") := .data[[paste0(v, "_b")]] / sd(.data[[paste0(v, "_b")]]),
           !!paste0(v, "_w") := .data[[paste0(v, "_w")]] / sd(.data[[paste0(v, "_w")]]))
}
for (v in c("ref", "sem", "cau", "sem2", "tem", "add", "log")) sec <- wb(sec, v)
A <- A0 %>% inner_join(sec %>% select(-story_id), by = "section_uid") %>%
  mutate(element = relevel(factor(attribute1), ref = "action"), fkgl_z = z(fkgl), logw_z = z(log(n_words)),
         wps_z = z(words_per_sentence), spw_z = z(syllables_per_word), origin = factor(origin))
if (permuted) A$implicit <- rbinom(nrow(A), 1, mean(Q$implicit))

ctrl <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
m0_two <- glmer(implicit ~ element + fkgl_z + logw_z + (1 | story_id) + (1 | story_id:section), data = A,
                family = binomial, control = ctrl)
sec_var <- as.data.frame(VarCorr(m0_two)) %>% filter(grp == "story_id:section") %>% pull(vcov)
re_A <- if (isSingular(m0_two) && sec_var < 1e-8) "(1 | story_id)" else "(1 | story_id) + (1 | story_id:section)"
fit <- function(rhs, data) glmer(as.formula(paste("implicit ~", rhs, "+", re_A)), data = data, family = binomial, control = ctrl)
get <- function(m, term) { s <- summary(m)$coefficients[term, ]
  c(b = s[[1]], se = s[[2]], p = s[[4]], OR = exp(s[[1]]), OR_lo = exp(s[[1]] - 1.96 * s[[2]]), OR_hi = exp(s[[1]] + 1.96 * s[[2]])) }

dims <- list(referential = "ref", `semantic (LSA)` = "sem", `causal connectives` = "cau")
variants <- list(
  `0 Main analysis`                          = list(data = A, rhs = "element + fkgl_z + logw_z"),
  `1 Narrative element removed`              = list(data = A, rhs = "fkgl_z + logw_z"),
  `2 Labels agreed by both annotators`       = list(data = filter(A, !is.na(implicit_2) & implicit == implicit_2), rhs = "element + fkgl_z + logw_z"),
  `3 Duplicated questions removed`           = list(data = filter(A, dup_question_in_story == 0), rhs = "element + fkgl_z + logw_z"),
  `4 Local/summary labels, not links`        = list(data = filter(A, local_or_sum == "local"), rhs = "element + fkgl_z + logw_z"),
  `5 FKGL components instead of FKGL`        = list(data = A, rhs = "element + wps_z + spw_z + logw_z"),
  `7 Collection as fixed effect`             = list(data = A, rhs = "element + fkgl_z + logw_z + origin"),
  `8 Sections under 50 words removed`        = list(data = filter(A, n_words >= 50), rhs = "element + fkgl_z + logw_z")
)
rows <- list()
for (vn in names(variants)) for (dn in names(dims)) {
  v <- variants[[vn]]; d <- dims[[dn]]
  m <- fit(paste(v$rhs, "+", paste0(d, "_w"), "+", paste0(d, "_b")), v$data)
  rows[[length(rows) + 1]] <- data.frame(variant = vn, dimension = dn, n_questions = nrow(v$data),
                                         n_stories = n_distinct(v$data$story_id), t(get(m, paste0(d, "_w"))))
}
# 9: lexical indices only -> the semantic model is omitted (referential and causal models equal the main analysis)
# 10: word2vec added to the semantic measure
m10 <- fit("element + fkgl_z + logw_z + sem2_w + sem2_b", A)
rows[[length(rows) + 1]] <- data.frame(variant = "10 Word2vec added (semantic)", dimension = "semantic (LSA)",
                                       n_questions = nrow(A), n_stories = n_distinct(A$story_id), t(get(m10, "sem2_w")))
S <- bind_rows(rows) %>% group_by(variant) %>% mutate(p_holm = if (n() == 3) p.adjust(p, "holm") else p) %>% ungroup()
write_csv(S, file.path(out, "sensitivity_within_story_slopes.csv"))

# ------------------------------------------------------------------ Model B variants (exploratory)
glob <- function(T, cols) T %>% transmute(story_id, g = rowMeans(sapply(cols, function(cn) z(T[[cn]]))))
Gs <- RT %>% select(story_id, fkgl, n_words) %>% mutate(fkgl_s = z(fkgl), logw_s = z(log(n_words)))
B0 <- Q %>% filter(n_cor_sections > 1) %>% mutate(element = relevel(factor(attribute1), ref = "action")) %>%
  left_join(Gs, by = "story_id")
if (permuted) B0$implicit <- rbinom(nrow(B0), 1, mean(Q$implicit))
bvars <- list(`0 Main (sections as paragraphs; overlap + LSA)` = glob(TG, c("adjacent_overlap_cw_para", "lsa_1_all_para")),
              `6 Original paragraphs` = glob(TO, c("adjacent_overlap_cw_para", "lsa_1_all_para")),
              `9 Lexical only (overlap)` = glob(TG, c("adjacent_overlap_cw_para")),
              `10 Word2vec added` = glob(TG, c("adjacent_overlap_cw_para", "lsa_1_all_para", "word2vec_1_all_para")))
SB <- bind_rows(lapply(names(bvars), function(vn) {
  d <- B0 %>% left_join(bvars[[vn]] %>% mutate(g = z(g)), by = "story_id")
  m <- glmer(implicit ~ element + fkgl_s + logw_s + g + (1 | story_id), data = d, family = binomial, control = ctrl)
  data.frame(variant = vn, n_questions = nrow(d), t(get(m, "g")))
}))
write_csv(SB, file.path(out, "sensitivity_modelB_global_exploratory.csv"))

# ------------------------------------------------------------------ exploratory analyses
E1 <- bind_rows(lapply(c(temporal = "tem", additive = "add", logical = "log"), function(d) {
  m <- fit(paste("element + fkgl_z + logw_z +", paste0(d, "_w"), "+", paste0(d, "_b")), A)
  data.frame(t(get(m, paste0(d, "_w"))))
}), .id = "connective")
write_csv(E1, file.path(out, "exploratory_other_connectives.csv"))

E2 <- bind_rows(lapply(names(dims), function(dn) {
  d <- dims[[dn]]; w <- paste0(d, "_w")
  m_add <- fit(paste("element + fkgl_z + logw_z +", w, "+", paste0(d, "_b")), A)
  m_int <- fit(paste("element * ", w, "+ fkgl_z + logw_z +", paste0(d, "_b")), A)
  lr <- anova(m_add, m_int)
  b <- fixef(m_int); V <- as.matrix(vcov(m_int)); lev <- levels(A$element)
  bind_rows(lapply(lev, function(l) {
    k <- c(w, if (l != lev[1]) paste0("element", l, ":", w))
    est <- sum(b[k]); se <- sqrt(sum(V[k, k]))
    data.frame(dimension = dn, element = l, n = sum(A$element == l), OR = exp(est),
               OR_lo = exp(est - 1.96 * se), OR_hi = exp(est + 1.96 * se), p = 2 * pnorm(-abs(est / se)),
               LRT_chisq = lr$Chisq[2], LRT_df = lr$Df[2], LRT_p = lr$`Pr(>Chisq)`[2])
  }))
}))
write_csv(E2, file.path(out, "exploratory_element_by_cohesion.csv"))
print(as.data.frame(S), digits = 3); print(as.data.frame(SB), digits = 3); print(as.data.frame(E1), digits = 3)
print(as.data.frame(E2 %>% distinct(dimension, LRT_chisq, LRT_df, LRT_p)), digits = 3)

# ------------------------------------------------------------------ exploratory: does a section's causal-connective
# incidence predict which narrative element its questions target? (explains sensitivity analysis 1)
A$is_causal_q <- as.integer(A$attribute1 == "causal relationship")
m_el <- glmer(as.formula(paste("is_causal_q ~ fkgl_z + logw_z + cau_w + cau_b +", re_A)), data = A, family = binomial, control = ctrl)
E3 <- data.frame(outcome = "question targets a causal relationship", n = nrow(A), t(get(m_el, "cau_w")))
write_csv(E3, file.path(out, "exploratory_causal_connectives_predict_causal_questions.csv"))
print(as.data.frame(E3), digits = 3)
