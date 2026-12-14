# 03_models.R
# Main models for the FairytaleQA cohesion study (concept note, Section 4.4).
#
# Usage:
#   Rscript 03_models.R <study_folder> --permuted  # code check: outcome replaced by random draws
#   Rscript 03_models.R <study_folder>             # the analysis
# Output: 04_results/models/  (or 04_results/models_PERMUTED_CODE_TEST/)
# Packages: lme4, glmmTMB, performance, DHARMa, MASS, dplyr, readr

args <- commandArgs(trailingOnly = TRUE)
study <- args[1]
permuted <- "--permuted" %in% args
suppressPackageStartupMessages({
  library(lme4); library(glmmTMB); library(performance); library(DHARMa)
  library(MASS); library(dplyr); library(readr)
})
set.seed(20261213)
P <- file.path(study, "02_data_processed")
out <- file.path(study, "04_results", if (permuted) "models_PERMUTED_CODE_TEST" else "models")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
cache <- file.path(Sys.getenv("CS_WORKDIR", study), ".cache"); dir.create(cache, showWarnings = FALSE)
z  <- function(x) (x - mean(x, na.rm = TRUE)) / sd(x, na.rm = TRUE)
rd <- function(f) read_csv(file.path(P, f), show_col_types = FALSE)

Q  <- rd("questions_master.csv")
ST <- rd("stories_master.csv")
RS <- rd("readability_sections.csv")
RT <- rd("readability_stories.csv")
TS <- rd("taaco_output/taaco_sections.csv") %>% mutate(section_uid = sub("\\.txt$", "", Filename))
TG <- rd("taaco_output/taaco_stories_sectionpara.csv") %>% mutate(story_id = sub("\\.txt$", "", Filename))

# ------------------------------------------------------------------ Sample A: single-section questions
A0 <- Q %>% filter(n_cor_sections == 1) %>%
  mutate(section = as.integer(cor_sections), section_uid = sprintf("%s__s%02d", story_id, section))
sec <- RS %>% filter(n_sentences >= 2, section_uid %in% A0$section_uid) %>%
  select(section_uid, story_id, fkgl, n_words, words_per_sentence, syllables_per_word) %>%
  left_join(TS %>% select(section_uid, adjacent_overlap_cw_sent, adjacent_overlap_argument_sent,
                          lsa_1_all_sent, word2vec_1_all_sent, all_causal), by = "section_uid") %>%
  mutate(ref = (z(adjacent_overlap_cw_sent) + z(adjacent_overlap_argument_sent)) / 2,
         sem = z(lsa_1_all_sent),
         cau = all_causal)
wb <- function(d, v) {               # within/between split over the story's sections, each scaled to SD = 1
  d %>% group_by(story_id) %>%
    mutate(!!paste0(v, "_b") := mean(.data[[v]]), !!paste0(v, "_w") := .data[[v]] - mean(.data[[v]])) %>%
    ungroup() %>%
    mutate(!!paste0(v, "_b") := .data[[paste0(v, "_b")]] / sd(.data[[paste0(v, "_b")]]),
           !!paste0(v, "_w") := .data[[paste0(v, "_w")]] / sd(.data[[paste0(v, "_w")]]))
}
for (v in c("ref", "sem", "cau")) sec <- wb(sec, v)
A <- A0 %>% inner_join(sec %>% select(-story_id), by = "section_uid") %>%
  mutate(element = relevel(factor(attribute1), ref = "action"), fkgl_z = z(fkgl), logw_z = z(log(n_words)))
if (permuted) A$implicit <- rbinom(nrow(A), 1, mean(Q$implicit))
n_excl_sent <- nrow(A0) - nrow(A)

# ------------------------------------------------------------------ random-effect structure, decided once
ctrl <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
base <- "element + fkgl_z + logw_z"
m0_two <- glmer(as.formula(paste("implicit ~", base, "+ (1 | story_id) + (1 | story_id:section)")),
                data = A, family = binomial, control = ctrl)
sec_var <- as.data.frame(VarCorr(m0_two)) %>% filter(grp == "story_id:section") %>% pull(vcov)
re_A <- if (isSingular(m0_two) && sec_var < 1e-8) "(1 | story_id)" else "(1 | story_id) + (1 | story_id:section)"
fitA <- function(rhs, data = A) glmer(as.formula(paste("implicit ~", rhs, "+", re_A)), data = data,
                                      family = binomial, control = ctrl)

m0     <- fitA(base)
m_ref  <- fitA(paste(base, "+ ref_w + ref_b"))
m_sem  <- fitA(paste(base, "+ sem_w + sem_b"))
m_cau  <- fitA(paste(base, "+ cau_w + cau_b"))
m_btw  <- fitA(paste(base, "+ ref_b + sem_b + cau_b"))
m_full <- fitA(paste(base, "+ ref_w + ref_b + sem_w + sem_b + cau_w + cau_b"))
Ac     <- A %>% filter(attribute1 == "causal relationship")
m_h3b  <- fitA("fkgl_z + logw_z + cau_w + cau_b", Ac)

# ------------------------------------------------------------------ Sample B and story-level variables
Gs <- TG %>% transmute(story_id, global = (z(adjacent_overlap_cw_para) + z(lsa_1_all_para)) / 2) %>%
  left_join(RT %>% select(story_id, fkgl, n_words), by = "story_id") %>%
  mutate(global_z = z(global), fkgl_s = z(fkgl), logw_s = z(log(n_words)))
B <- Q %>% filter(n_cor_sections > 1) %>% left_join(Gs, by = "story_id") %>%
  mutate(element = relevel(factor(attribute1), ref = "action"))
if (permuted) B$implicit <- rbinom(nrow(B), 1, mean(Q$implicit))
mB <- glmer(implicit ~ element + fkgl_s + logw_s + global_z + (1 | story_id), data = B, family = binomial, control = ctrl)

Cst <- ST %>% select(story_id, n_questions, n_implicit) %>%
  left_join(sec %>% group_by(story_id) %>% summarise(ref_m = mean(ref), sem_m = mean(sem), cau_m = mean(cau)), by = "story_id") %>%
  left_join(Gs %>% select(story_id, global_z, fkgl_s, logw_s), by = "story_id") %>%
  mutate(across(c(ref_m, sem_m, cau_m), z))
if (permuted) Cst$n_implicit <- rbinom(nrow(Cst), Cst$n_questions, sum(Cst$n_implicit) / sum(Cst$n_questions))
mC <- glmmTMB(cbind(n_implicit, n_questions - n_implicit) ~ ref_m + sem_m + cau_m + global_z + fkgl_s + logw_s,
              data = Cst, family = betabinomial)

# ------------------------------------------------------------------ helpers
fx <- function(m, model) {
  s <- summary(m)$coefficients; if (is.list(s)) s <- s$cond
  data.frame(model = model, term = rownames(s), b = s[, 1], se = s[, 2], z = s[, 3], p = s[, 4],
             OR = exp(s[, 1]), OR_lo = exp(s[, 1] - 1.96 * s[, 2]), OR_hi = exp(s[, 1] + 1.96 * s[, 2]),
             row.names = NULL)
}
ame <- function(m, term) {           # average marginal effect, percentage points per 1 SD (population level)
  p <- predict(m, type = "response", re.form = NA); 100 * mean(fixef(m)[[term]] * p * (1 - p))
}
equiv <- function(b, se, lo = log(0.9), hi = log(1 / 0.9)) {   # two one-sided tests
  max(1 - pnorm((b - lo) / se), pnorm((b - hi) / se))
}

# ------------------------------------------------------------------ results
all_fx <- bind_rows(fx(m0, "A0_baseline"), fx(m_ref, "A1_referential"), fx(m_sem, "A2_semantic"),
                    fx(m_cau, "A3_causal"), fx(m_btw, "A4_between_only"), fx(m_full, "A5_full"),
                    fx(m_h3b, "A6_causal_questions_H3b"), fx(mB, "B_multisection_exploratory"),
                    fx(mC, "C_story_betabinomial"))
write_csv(all_fx, file.path(out, "fixed_effects_all_models.csv"))

conf <- bind_rows(fx(m_ref, "referential") %>% filter(term == "ref_w"),
                  fx(m_sem, "semantic (LSA)") %>% filter(term == "sem_w"),
                  fx(m_cau, "causal connectives") %>% filter(term == "cau_w")) %>%
  mutate(p_holm = p.adjust(p, "holm"),
         OR_lo90 = exp(b - 1.645 * se), OR_hi90 = exp(b + 1.645 * se),
         p_equivalence_0.90 = mapply(equiv, b, se),
         AME_pp_per_SD = c(ame(m_ref, "ref_w"), ame(m_sem, "sem_w"), ame(m_cau, "cau_w")))
write_csv(conf, file.path(out, "confirmatory_within_story_slopes.csv"))

h3b <- fx(m_h3b, "H3b causal questions") %>% filter(term == "cau_w") %>%
  mutate(AME_pp_per_SD = ame(m_h3b, "cau_w"), p_equivalence_0.90 = equiv(b, se))
write_csv(h3b, file.path(out, "H3b_causal_questions.csv"))
lrt <- anova(m_btw, m_full)
write_csv(as.data.frame(lrt) %>% mutate(model = rownames(lrt)), file.path(out, "H2_likelihood_ratio_test.csv"))
write_csv(fx(mB, "B") %>% filter(term == "global_z") %>% mutate(AME_pp_per_SD = ame(mB, "global_z")),
          file.path(out, "modelB_global_exploratory.csv"))

r2 <- bind_rows(lapply(list(baseline = m0, between_only = m_btw, full = m_full),
                       function(m) as.data.frame(r2_nakagawa(m))), .id = "model")
write_csv(r2, file.path(out, "r2_nakagawa.csv"))
write_csv(as.data.frame(check_collinearity(m_full)), file.path(out, "vif_full_model.csv"))
v_story <- as.data.frame(VarCorr(m0))$vcov[1]
sim <- simulateResiduals(m_full, n = 1000)
diag <- data.frame(
  model = "A5_full",
  random_effects = re_A, section_variance_two_level_baseline = sec_var,
  story_variance_baseline = v_story, ICC_story_baseline = v_story / (v_story + pi^2 / 3),
  dharma_uniformity_p = testUniformity(sim, plot = FALSE)$p.value,
  dharma_dispersion_p = testDispersion(sim, plot = FALSE)$p.value,
  dharma_outliers_p = testOutliers(sim, plot = FALSE, type = "bootstrap")$p.value,
  modelC_dispersion_phi = sigma(mC))
write_csv(diag, file.path(out, "diagnostics.csv"))

# Average adjusted predictions over the within-story cohesion range (5th-95th percentile), 95% CIs
# from 2,000 draws of the fixed effects (population level, other covariates as observed)
pred_curve <- function(m, data, term, label) {
  grid <- seq(quantile(data[[term]], .05), quantile(data[[term]], .95), length.out = 40)
  X0 <- model.matrix(lme4::nobars(formula(m))[-2], data)
  B <- mvrnorm(2000, fixef(m), as.matrix(vcov(m)))
  j <- which(colnames(X0) == term)
  do.call(rbind, lapply(grid, function(g) {
    X <- X0; X[, j] <- g
    eta_hat <- X %*% fixef(m); sims <- plogis(X %*% t(B))
    data.frame(dimension = label, x = g, p = mean(plogis(eta_hat)),
               lo = quantile(colMeans(sims), .025), hi = quantile(colMeans(sims), .975))
  }))
}
preds <- bind_rows(pred_curve(m_ref, A, "ref_w", "Referential overlap"),
                   pred_curve(m_sem, A, "sem_w", "Semantic similarity (LSA)"),
                   pred_curve(m_cau, A, "cau_w", "Causal connectives"),
                   pred_curve(m_h3b, Ac, "cau_w", "Causal connectives: causal-relationship questions"))
write_csv(preds, file.path(out, "predicted_probabilities.csv"))
saveRDS(list(m0 = m0, m_ref = m_ref, m_sem = m_sem, m_cau = m_cau, m_btw = m_btw, m_full = m_full,
             m_h3b = m_h3b, mB = mB, mC = mC, re_A = re_A),
        file.path(cache, if (permuted) "models_permuted.rds" else "models_main.rds"))

writeLines(c(
  sprintf("permuted outcome (code check): %s", permuted),
  sprintf("Sample A: %d questions, %d sections, %d stories (excluded for <2 sentences: %d questions)",
          nrow(A), n_distinct(A$section_uid), n_distinct(A$story_id), n_excl_sent),
  sprintf("Causal-relationship questions (H3b): %d; Sample B: %d questions in %d stories; Model C: %d stories",
          nrow(Ac), nrow(B), n_distinct(B$story_id), nrow(Cst)),
  sprintf("Random effects for Model A: %s", re_A),
  paste("Singular fits:", paste(names(Filter(isSingular, list(m0 = m0, m_ref = m_ref, m_sem = m_sem, m_cau = m_cau,
        m_btw = m_btw, m_full = m_full, m_h3b = m_h3b, mB = mB))), collapse = ", "))
), file.path(out, "model_log.txt"))
cat(readLines(file.path(out, "model_log.txt")), sep = "\n")
