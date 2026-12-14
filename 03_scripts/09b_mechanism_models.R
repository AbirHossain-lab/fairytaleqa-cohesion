# 09b_mechanism_models.R
# Added robustness and mechanism checks for the causal-cohesion association (exploratory, added after the main
# analyses; reported as such). Same Sample A, covariates and random effects as 03_models.R.
#   1. Which part of TAACO's causal list carries the association: connectives (because, so, therefore, thus, hence,
#      consequently, due to), causal verbs and nouns (make, made, cause, result, ...), or the remaining items
#      (although, though, unless, ...)?
#   2. Presence versus absence of any listed item, and a non-linear (spline) check.
#   3. Answer sentence: does the association remain when the sentence that best matches the answer is left out?
# Usage: Rscript 09b_mechanism_models.R <study_folder>
# Output: 04_results/mechanism/

args <- commandArgs(trailingOnly = TRUE); study <- args[1]
suppressPackageStartupMessages({ library(lme4); library(dplyr); library(readr); library(splines) })
P <- file.path(study, "02_data_processed"); out <- file.path(study, "04_results", "mechanism")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
z  <- function(x) (x - mean(x, na.rm = TRUE)) / sd(x, na.rm = TRUE)
rd <- function(f) read_csv(file.path(P, f), show_col_types = FALSE)
Q <- rd("questions_master.csv"); RS <- rd("readability_sections.csv")
G <- rd("mechanism/section_causal_groups.csv"); QA <- rd("mechanism/question_answer_sentence.csv")
TS <- rd("taaco_output/taaco_sections.csv") %>% mutate(section_uid = sub("\\.txt$", "", Filename))

Q$qrow <- seq_len(nrow(Q)) - 1                                    # 0-based row, as written by 09a (q_uid repeats 10 times)
A0 <- Q %>% filter(n_cor_sections == 1) %>%
  mutate(section = as.integer(cor_sections), section_uid = sprintf("%s__s%02d", story_id, section))
sec <- RS %>% filter(n_sentences >= 2, section_uid %in% A0$section_uid) %>%
  select(section_uid, story_id, fkgl, n_words) %>%
  left_join(TS %>% select(section_uid, all_causal), by = "section_uid") %>%
  left_join(G, by = "section_uid") %>%
  mutate(cau = all_causal, conn = n_conn / nwords, verbnoun = n_verbnoun / nwords, other = n_other / nwords,
         because = n_because / nwords, any_causal = as.numeric(n_all > 0))
stopifnot(max(abs(sec$n_all / sec$nwords - sec$cau)) < 1e-9)          # same counts as TAACO
wb <- function(d, v, g = "story_id") {
  d %>% group_by(.data[[g]]) %>%
    mutate(!!paste0(v, "_b") := mean(.data[[v]]), !!paste0(v, "_w") := .data[[v]] - mean(.data[[v]])) %>% ungroup() %>%
    mutate(!!paste0(v, "_b") := .data[[paste0(v, "_b")]] / sd(.data[[paste0(v, "_b")]]),
           !!paste0(v, "_w") := .data[[paste0(v, "_w")]] / sd(.data[[paste0(v, "_w")]]))
}
for (v in c("cau", "conn", "verbnoun", "other", "because", "any_causal")) sec <- wb(sec, v)
A <- A0 %>% inner_join(sec %>% select(-story_id), by = "section_uid") %>%
  left_join(QA %>% select(-section_uid, -q_uid), by = "qrow") %>%
  mutate(element = relevel(factor(attribute1), ref = "action"), fkgl_z = z(fkgl), logw_z = z(log(n_words)))
stopifnot(nrow(A) == 9601)

ctrl <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
base <- "element + fkgl_z + logw_z"
fit <- function(rhs, data = A) glmer(as.formula(paste("implicit ~", rhs, "+ (1 | story_id)")), data = data,
                                     family = binomial, control = ctrl)
get <- function(m, term, label) { s <- summary(m)$coefficients[term, ]
  data.frame(analysis = label, term = term, n = nobs(m), OR = exp(s[[1]]), OR_lo = exp(s[[1]] - 1.96 * s[[2]]),
             OR_hi = exp(s[[1]] + 1.96 * s[[2]]), p = s[[4]]) }

# ---- 1. parts of TAACO's causal list (separate models, then together)
R1 <- bind_rows(
  get(fit(paste(base, "+ cau_w + cau_b")), "cau_w", "All listed items (main analysis)"),
  get(fit(paste(base, "+ conn_w + conn_b")), "conn_w", "Causal connectives only"),
  get(fit(paste(base, "+ because_w + because_b")), "because_w", "'because' only"),
  get(fit(paste(base, "+ verbnoun_w + verbnoun_b")), "verbnoun_w", "Causal verbs and nouns only"),
  get(fit(paste(base, "+ other_w + other_b")), "other_w", "Other listed items only"))
mj <- fit(paste(base, "+ conn_w + verbnoun_w + other_w + conn_b + verbnoun_b + other_b"))
R1 <- bind_rows(R1, get(mj, "conn_w", "Joint model: connectives"), get(mj, "verbnoun_w", "Joint model: verbs and nouns"),
                get(mj, "other_w", "Joint model: other items"))
mc <- fit("fkgl_z + logw_z + conn_w + conn_b", filter(A, attribute1 == "causal relationship"))
R1 <- bind_rows(R1, get(mc, "conn_w", "Causal connectives only, causal-relationship questions"))
write_csv(R1, file.path(out, "causal_list_parts.csv"))

# ---- 2. presence/absence and non-linearity
m_any <- fit(paste(base, "+ any_causal_w + any_causal_b"))
m_lin <- fit(paste(base, "+ cau_w + cau_b"))
m_spl <- fit(paste(base, "+ ns(cau_w, df = 3) + cau_b"))
lr <- anova(m_lin, m_spl)
A$cau_w_q <- cut(A$cau_w, quantile(A$cau_w, 0:4 / 4), include.lowest = TRUE, labels = paste0("Q", 1:4))
m_q <- fit(paste(base, "+ cau_w_q + cau_b"))
R2 <- bind_rows(get(m_any, "any_causal_w", "Any listed item present (within story)"),
                get(m_q, "cau_w_qQ2", "Quartile 2 vs 1 of within-story incidence"),
                get(m_q, "cau_w_qQ3", "Quartile 3 vs 1"), get(m_q, "cau_w_qQ4", "Quartile 4 vs 1")) %>%
  mutate(spline_vs_linear_chisq = lr$Chisq[2], spline_vs_linear_df = lr$Df[2], spline_vs_linear_p = lr$`Pr(>Chisq)`[2])
write_csv(R2, file.path(out, "presence_and_nonlinearity.csv"))

# ---- 3. answer sentence
A <- A %>% mutate(out_all = pmax(n_all - ans_sent_all, 0) / pmax(nwords - ans_sent_words, 1),
                  ans_has_all = as.numeric(ans_sent_all > 0), ans_has_conn = as.numeric(ans_sent_conn > 0))
A <- wb(A, "out_all")
m_out <- fit(paste(base, "+ out_all_w + out_all_b"))
m_ans <- fit(paste(base, "+ ans_has_all + out_all_w + out_all_b"))
m_ansc <- fit(paste(base, "+ ans_has_conn + cau_w + cau_b"))
R3 <- bind_rows(get(m_out, "out_all_w", "Listed items outside the answer sentence (within story)"),
                get(m_ans, "ans_has_all", "Answer sentence contains a listed item"),
                get(m_ans, "out_all_w", "Outside the answer sentence, adjusted for answer sentence"),
                get(m_ansc, "ans_has_conn", "Answer sentence contains a causal connective (adjusted for section incidence)"))
write_csv(R3, file.path(out, "answer_sentence_models.csv"))
D3 <- A %>% group_by(label = ifelse(implicit == 1, "implicit", "explicit")) %>%
  summarise(n = n(), median_match_share = median(match_share, na.rm = TRUE),
            pct_answer_sentence_any_listed = 100 * mean(ans_has_all), pct_answer_sentence_connective = 100 * mean(ans_has_conn))
D3e <- A %>% filter(attribute1 %in% c("causal relationship", "feeling")) %>%
  group_by(element = attribute1, label = ifelse(implicit == 1, "implicit", "explicit")) %>%
  summarise(n = n(), pct_answer_sentence_connective = 100 * mean(ans_has_conn), .groups = "drop")
write_csv(bind_rows(D3, D3e), file.path(out, "answer_sentence_descriptives.csv"))

# ---- smallest effect of interest on the probability scale (for the equivalence bound)
p0 <- mean(A$implicit); lo <- qlogis(p0)
write_csv(data.frame(base_rate = p0, p_at_OR_0.90 = plogis(lo + log(0.9)), p_at_OR_1.11 = plogis(lo + log(1 / 0.9))),
          file.path(out, "equivalence_bound_probability_scale.csv"))

options(width = 200)
print(R1, digits = 3); print(R2, digits = 3); print(R3, digits = 3); print(as.data.frame(bind_rows(D3, D3e)), digits = 3)
print(read.csv(file.path(out, "equivalence_bound_probability_scale.csv")), digits = 4)
