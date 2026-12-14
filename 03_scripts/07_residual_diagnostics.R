# 07_residual_diagnostics.R
# Simulated-residual checks for the full Model A (DHARMa, 1,000 simulations) and a record of software versions.
# Needs the models saved by 03_models.R in <CS_WORKDIR or study>/.cache/models_main.rds.
# Usage: Rscript 07_residual_diagnostics.R <study_folder>
# Output: 04_results/models/residual_diagnostics.csv, dharma_scaled_residuals_full_model.csv, software_versions.txt

args <- commandArgs(trailingOnly = TRUE); study <- args[1]
suppressPackageStartupMessages({ library(lme4); library(DHARMa) })
set.seed(7)
out <- file.path(study, "04_results", "models")
M <- readRDS(file.path(Sys.getenv("CS_WORKDIR", study), ".cache", "models_main.rds"))
m <- M$m_full
sim <- simulateResiduals(m, n = 1000)
u <- testUniformity(sim, plot = FALSE)
d <- testDispersion(sim, plot = FALSE)
o <- testOutliers(sim, plot = FALSE, type = "bootstrap")
res <- data.frame(model = "A5_full", n_sim = 1000, dharma_uniformity_D = unname(u$statistic), dharma_uniformity_p = u$p.value,
                  dharma_dispersion_ratio = unname(d$statistic), dharma_dispersion_p = d$p.value, dharma_outliers_p = o$p.value)
write.csv(res, file.path(out, "residual_diagnostics.csv"), row.names = FALSE)
write.csv(data.frame(scaled = sim$scaledResiduals, fitted_pop = predict(m, type = "response", re.form = NA),
                     element = m@frame$element, cau_w = m@frame$cau_w, ref_w = m@frame$ref_w, sem_w = m@frame$sem_w),
          file.path(out, "dharma_scaled_residuals_full_model.csv"), row.names = FALSE)
pk <- c("lme4", "glmmTMB", "performance", "DHARMa", "dplyr", "readr")
yr <- function(p) substr(packageDescription(p)$`Date/Publication` %||% packageDescription(p)$Date %||% "n.d.", 1, 4)
`%||%` <- function(a, b) if (is.null(a)) b else a
writeLines(c(sprintf("R=%s", paste(R.version$major, R.version$minor, sep = ".")), sprintf("R_year=%s", R.version$year),
             sapply(pk, function(p) sprintf("%s=%s", p, as.character(packageVersion(p)))),
             sapply(pk, function(p) sprintf("%s_year=%s", p, yr(p)))),
           file.path(out, "software_versions.txt"))
print(res, digits = 4); cat(readLines(file.path(out, "software_versions.txt")), sep = "\n")
