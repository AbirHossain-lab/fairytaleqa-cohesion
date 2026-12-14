# 04_power_simulation.R
# Simulation-based sensitivity (power) analysis for the confirmatory within-story slope (Model A).
# Written so that it never looks at a cohesion or readability association:
#   * The only model fitted to the real outcome is   implicit ~ element + (1|story) + (1|story:section)
#     (narrative element and the outcome's clustering were already described in the corpus descriptives).
#   * Its estimates, plus a chosen odds ratio for the within-story cohesion slope, generate simulated
#     outcomes on the real design: real stories, sections, question counts, element labels and real
#     predictor values (referential composite within/between, FKGL, log length), none of them linked
#     to the real outcome.
#   * Each simulated data set is refitted with the confirmatory Model A and the within-story slope is
#     tested at alpha = .05/3 (two-sided), as in the main analysis.
#
# Usage: Rscript 04_power_simulation.R <study_folder> <n_sims_per_OR>
# Output: 04_results/power/

args <- commandArgs(trailingOnly = TRUE)
study <- args[1]; nsim <- as.integer(args[2])
suppressPackageStartupMessages({ library(lme4); library(dplyr); library(readr) })
set.seed(20261213)
P <- file.path(study, "02_data_processed")
out <- file.path(study, "04_results", "power"); dir.create(out, recursive = TRUE, showWarnings = FALSE)
z <- function(x) (x - mean(x, na.rm = TRUE)) / sd(x, na.rm = TRUE)
rd <- function(f) read_csv(file.path(P, f), show_col_types = FALSE)

Q  <- rd("questions_master.csv"); RS <- rd("readability_sections.csv")
TS <- rd("taaco_output/taaco_sections.csv") %>% mutate(section_uid = sub("\\.txt$", "", Filename))

# Sample A exactly as in 03_models.R
A <- Q %>% filter(n_cor_sections == 1) %>%
  mutate(section = as.integer(cor_sections), section_uid = sprintf("%s__s%02d", story_id, section))
sec <- RS %>% filter(n_sentences >= 2, section_uid %in% A$section_uid) %>%
  select(section_uid, story_id, fkgl, n_words) %>%
  left_join(TS %>% select(section_uid, adjacent_overlap_cw_sent, adjacent_overlap_argument_sent), by = "section_uid") %>%
  mutate(ref = (z(adjacent_overlap_cw_sent) + z(adjacent_overlap_argument_sent)) / 2) %>%
  group_by(story_id) %>% mutate(ref_b = mean(ref), ref_w = ref - mean(ref)) %>% ungroup() %>%
  mutate(ref_b = ref_b / sd(ref_b), ref_w = ref_w / sd(ref_w))
A <- A %>% inner_join(sec %>% select(-story_id), by = "section_uid") %>%
  mutate(element = relevel(factor(attribute1), ref = "action"), fkgl_z = z(fkgl), logw_z = z(log(n_words)),
         sec_id = interaction(story_id, section, drop = TRUE))

ctrl <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
# --- the only fit to the real outcome: element + clustering (no cohesion, no readability)
m_null <- glmer(implicit ~ element + (1 | story_id) + (1 | story_id:section), data = A, family = binomial, control = ctrl)
vc <- as.data.frame(VarCorr(m_null))
sd_story <- vc$sdcor[vc$grp == "story_id"]; sd_sec <- vc$sdcor[vc$grp == "story_id:section"]
Xel <- model.matrix(~ element, A); b_el <- fixef(m_null)
eta_fixed <- as.vector(Xel %*% b_el)
st_idx <- as.integer(factor(A$story_id)); sc_idx <- as.integer(A$sec_id)
n_st <- max(st_idx); n_sc <- max(sc_idx)

# If the section-level variance is estimated at zero, the singular-fit rule drops (1 | story:section);
# the simulated truth and the refits then use (1 | story) only, as the confirmatory model would.
# same rule as 03_models.R: singular fit with section-level variance < 1e-8
re_terms <- if (isSingular(m_null) && sd_sec^2 < 1e-8) "(1 | story_id)" else "(1 | story_id) + (1 | story_id:section)"
f_sim <- as.formula(paste("y ~ element + fkgl_z + logw_z + ref_w + ref_b +", re_terms))
one_sim <- function(logOR) {
  eta <- eta_fixed + rnorm(n_st, 0, sd_story)[st_idx] + rnorm(n_sc, 0, sd_sec)[sc_idx] + logOR * A$ref_w
  d <- A; d$y <- rbinom(nrow(d), 1, plogis(eta))
  m <- suppressMessages(suppressWarnings(glmer(f_sim, data = d, family = binomial, control = ctrl)))
  s <- summary(m)$coefficients["ref_w", ]
  c(est = s[[1]], p = s[[4]])
}
ORs <- c(0.88, 0.90, 0.92, 0.94, 0.96)
alpha <- 0.05 / 3
t0 <- Sys.time()
res <- bind_rows(lapply(ORs, function(or) {
  r <- t(replicate(nsim, one_sim(log(or))))
  data.frame(OR = or, n_sims = nsim, power = mean(r[, "p"] < alpha & r[, "est"] < 0),
             mc_se = sqrt(mean(r[, "p"] < alpha & r[, "est"] < 0) * (1 - mean(r[, "p"] < alpha & r[, "est"] < 0)) / nsim),
             mean_est_OR = exp(mean(r[, "est"])))
}))
mins <- as.numeric(difftime(Sys.time(), t0, units = "mins"))
write_csv(res, file.path(out, "power_within_story_slope.csv"))
writeLines(c(
  sprintf("Design: %d questions, %d sections, %d stories (Sample A)", nrow(A), n_sc, n_st),
  sprintf("Null model (real outcome, element + clustering only): SD story = %.3f, SD section = %.2e", sd_story, sd_sec),
  sprintf("Alpha = .05/3 two-sided, effect counted only if negative; %d simulations per OR; %.1f minutes", nsim, mins),
  "Simulated predictor: referential composite (within-story part, per SD); FKGL, log length and the between-story term entered with zero true effect.",
  paste("Random effects in simulation and refits:", re_terms)
), file.path(out, "power_log.txt"))
print(res); cat(readLines(file.path(out, "power_log.txt")), sep = "\n")
