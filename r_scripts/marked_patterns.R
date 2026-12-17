# Edge-corrected marked point pattern functions (markcorr, markvario, Kmark, Kcross, Lcross, pcfcross)
# and deterministic random-labeling / track-restricted Monte Carlo tests via spatstat & GET.

get_script_dir <- function() {
  cmd_args <- commandArgs(trailingOnly = FALSE)
  file_arg <- cmd_args[grepl("^--file=", cmd_args)]
  if (length(file_arg) > 0) {
    return(dirname(normalizePath(sub("^--file=", "", file_arg[1]))))
  }
  return("r_scripts")
}

source(file.path(get_script_dir(), "common_io.R"))
suppressPackageStartupMessages(library(Matrix))

cli <- parse_cli_args()
set.seed(cli$seed)
inp <- load_bridge_inputs(cli$input_dir)
pts <- inp$pts
W <- inp$W
cfg <- inp$cfg
vers <- get_runtime_versions()

pat_label <- if (!is.null(cfg$pattern)) as.character(cfg$pattern) else "pattern"
alpha_val <- if (!is.null(cfg$alpha)) as.numeric(cfg$alpha) else 0.05
nsim_val <- if (!is.null(cfg$nsim)) as.integer(cfg$nsim) else 999L
r_max_req <- if (!is.null(cfg$r_max_km)) as.numeric(cfg$r_max_km) else 120.0
n_r <- if (!is.null(cfg$n_r)) as.integer(cfg$n_r) else 25L
rlabel_mode <- if (!is.null(cfg$rlabel_mode)) as.character(cfg$rlabel_mode) else "rlabel"
cont_marks <- if (!is.null(cfg$continuous_marks)) as.character(unlist(cfg$continuous_marks)) else c("max_pp", "area_tb", "total_duration")
cat_marks <- if (!is.null(cfg$categorical_marks)) as.character(unlist(cfg$categorical_marks)) else c("pp_10rate", "tb_overshoot")

rmax_limit <- spatstat.explore::rmax.rule("K", W)
r_max_use <- min(r_max_req, rmax_limit)
if (!is.finite(r_max_use) || r_max_use <= 0) r_max_use <- rmax_limit
r_vals <- seq(0, r_max_use, length.out = max(n_r, 11L))

empty_mark_df <- data.frame(
  pattern = character(0), mark_col = character(0), `function` = character(0),
  r_km = numeric(0), obs = numeric(0), theo = numeric(0), lo = numeric(0), hi = numeric(0),
  edge_correction = character(0), rlabel_mode = character(0),
  stringsAsFactors = FALSE, check.names = FALSE
)
empty_cross_df <- data.frame(
  pattern = character(0), mark_col = character(0), type_i = character(0), type_j = character(0),
  `function` = character(0), r_km = numeric(0), obs = numeric(0), theo = numeric(0),
  lo = numeric(0), hi = numeric(0), edge_correction = character(0), rlabel_mode = character(0),
  stringsAsFactors = FALSE, check.names = FALSE
)

if (nrow(pts) < 10) {
  write.csv(empty_mark_df, file.path(cli$output_dir, "mark_functions.csv"), row.names = FALSE)
  write.csv(empty_cross_df, file.path(cli$output_dir, "cross_type_functions.csv"), row.names = FALSE)
  diag_rec <- list(list(
    test_id = paste0(pat_label, "_marked_insufficient_n"),
    pattern = pat_label,
    `function` = "markcorr/Kcross",
    null_model = rlabel_mode,
    edge_correction = "border",
    r_range_km = sprintf("[0.00, %.2f]", r_max_use),
    M_sims = nsim_val,
    seed = cli$seed,
    global_test = "MAD",
    T_obs = NA_real_,
    p_empirical = NA_real_,
    alpha = alpha_val,
    decision = "insufficient_n",
    status = "insufficient_n",
    n_points = nrow(pts),
    window_area_km2 = inp$window_area_km2,
    r_version = vers$r_version,
    spatstat_version = vers$spatstat_version,
    get_version = vers$get_version
  ))
  writeLines(jsonlite::toJSON(diag_rec, na = "null", auto_unbox = TRUE, pretty = TRUE),
             file.path(cli$output_dir, "marked_test_summary.json"))
  quit(status = 0)
}

safe_num <- function(v) {
  out <- as.numeric(v)
  out[!is.finite(out)] <- NA_real_
  out
}

ec_map <- c(iso = "isotropic", trans = "translate", border = "border", km = "km", han = "han", rs = "rs")
mark_rows <- list()
cross_rows <- list()
test_records <- list()

# Precompute closepairs & border distances once for fast vectorized MC random labeling
X_base <- spatstat.geom::ppp(pts$x_km, pts$y_km, window = W, check = FALSE)
bd_all <- as.numeric(spatstat.geom::bdist.points(X_base))
cp <- spatstat.geom::closepairs(X_base, rmax = r_max_use, what = "ijd")
cp_i <- cp$i
cp_j <- cp$j
cp_d <- cp$d

# Pre-build sparse bin adjacency matrices G_b for r_eval (exclude r = 0; gate i by bd >= r_mc[b] below)
r_mc <- r_vals[r_vals > 0]
eroded_areas <- sapply(r_mc, function(r_val) {
  er <- spatstat.geom::erosion(W, r_val)
  if (is.null(er)) 0.0 else spatstat.geom::area.owin(er)
})
valid_r_mc <- which(eroded_areas > 1e-6)
r_mc <- r_mc[valid_r_mc]
eroded_areas <- eroded_areas[valid_r_mc]

bins_idx <- findInterval(cp_d, r_mc, left.open = TRUE) + 1L
bins_idx[bins_idx < 1L] <- 1L
G_bins <- vector("list", length(r_mc))
n_all <- nrow(pts)
for (b in seq_along(r_mc)) {
  sel <- which(bins_idx == b)
  if (length(sel) > 0) {
    G_bins[[b]] <- Matrix::sparseMatrix(i = cp_i[sel], j = cp_j[sel], x = rep(1.0, length(sel)), dims = c(n_all, n_all))
  } else {
    G_bins[[b]] <- Matrix::sparseMatrix(i = integer(0), j = integer(0), x = numeric(0), dims = c(n_all, n_all))
  }
}

build_perm_matrix <- function(values_vec, n_sims, mode, track_ids) {
  n <- length(values_vec)
  P <- matrix(0.0, nrow = n, ncol = n_sims)
  if (mode == "track_restricted" && !is.null(track_ids) && length(unique(track_ids)) > 1L) {
    # Group points by track_id; permute track labels preserving intra-track correlation
    f_tr <- factor(track_ids)
    grp_idx <- split(seq_len(n), f_tr)
    u_vals <- tapply(values_vec, f_tr, function(v) v[1])
    n_tr <- length(grp_idx)
    sizes <- lengths(grp_idx)
    ord_idx <- unlist(grp_idx, use.names = FALSE)
    for (s in seq_len(n_sims)) {
      perm_tr <- u_vals[sample.int(n_tr)]
      P[ord_idx, s] <- rep(as.numeric(perm_tr), times = sizes)
    }
  } else {
    for (s in seq_len(n_sims)) {
      P[, s] <- as.numeric(sample(values_vec, n, replace = FALSE))
    }
  }
  P
}

eval_mc_curve_suite <- function(tid, fn_lbl, mark_lbl, r_v, obs_v, theo_v, sim_mat, ec_lbl, null_lbl, unit_lbl) {
  v_idx <- which(is.finite(obs_v) & is.finite(theo_v) & rowSums(is.finite(sim_mat)) == ncol(sim_mat))
  o_v <- obs_v[v_idx]; t_v <- theo_v[v_idx]; sm <- sim_mat[v_idx, , drop = FALSE]; rr <- r_v[v_idx]
  m_sims <- ncol(sm)
  t_obs_mad <- max(abs(o_v - t_v))
  t_sim_mad <- apply(abs(sm - t_v), 2, max)
  p_mad <- (1.0 + sum(t_sim_mad >= t_obs_mad - 1e-12)) / (m_sims + 1.0)
  dr <- if (length(rr) > 1) mean(diff(rr)) else 1.0
  t_obs_dclf <- sum((o_v - t_v)^2) * dr
  t_sim_dclf <- colSums((sm - t_v)^2) * dr
  p_dclf <- (1.0 + sum(t_sim_dclf >= t_obs_dclf - 1e-12)) / (m_sims + 1.0)

  make_rec <- function(suf, gname, tobs, pval) {
    list(
      test_id = paste0(tid, "_", suf),
      pattern = pat_label,
      `function` = fn_lbl,
      mark_col = mark_lbl,
      null_model = null_lbl,
      edge_correction = ec_lbl,
      r_range_km = sprintf("[%.2f, %.2f]", min(rr), max(rr)),
      M_sims = m_sims,
      seed = cli$seed,
      global_test = gname,
      T_obs = as.numeric(tobs),
      p_empirical = as.numeric(pval),
      alpha = alpha_val,
      decision = if (pval <= alpha_val) "se rechaza H0" else "no se rechaza H0",
      resampling_unit = unit_lbl,
      status = "ok",
      window_area_km2 = inp$window_area_km2,
      r_version = vers$r_version,
      spatstat_version = vers$spatstat_version,
      get_version = vers$get_version
    )
  }
  recs <- list(
    make_rec("mad", "MAD", t_obs_mad, p_mad),
    make_rec("dclf", "DCLF", t_obs_dclf, p_dclf)
  )
  lo_v <- apply(sm, 1, quantile, probs = 0.025, names = FALSE)
  hi_v <- apply(sm, 1, quantile, probs = 0.975, names = FALSE)
  if (requireNamespace("GET", quietly = TRUE) && m_sims >= 39L && length(rr) >= 5L) {
    cs <- GET::create_curve_set(list(r = rr, obs = o_v, sim_m = sm))
    ge <- tryCatch(GET::global_envelope_test(cs, type = "erl"), error = function(e) NULL)
    if (!is.null(ge)) {
      p_g <- as.numeric(attr(ge, "p"))
      if (length(p_g) == 1 && is.finite(p_g)) {
        recs[[3]] <- make_rec("get_erl", "GET_erl", t_obs_mad, p_g)
        df_g <- as.data.frame(ge)
        lo_v <- df_g$lo
        hi_v <- df_g$hi
      }
    }
  }
  list(recs = recs, lo = lo_v, hi = hi_v, r_out = rr)
}

# 1. Continuous marks: observed markcorr, markvario, Kmark + MC random-labeling for primary marks
for (mcol in cont_marks) {
  if (!(mcol %in% names(pts))) next
  m_raw <- suppressWarnings(as.numeric(pts[[mcol]]))
  fin <- is.finite(m_raw) & is.finite(pts$x_km) & is.finite(pts$y_km)
  m_sub <- m_raw[fin]
  if (length(m_sub) < 10L || sd(m_sub) <= 1e-12 || mean(m_sub) <= 0.0) {
    test_records[[length(test_records) + 1]] <- list(
      test_id = paste0(pat_label, "_", mcol, "_skipped"),
      pattern = pat_label, `function` = "markcorr", mark_col = mcol,
      null_model = rlabel_mode, edge_correction = "translate",
      r_range_km = sprintf("[0.00, %.2f]", max(r_vals)), M_sims = nsim_val, seed = cli$seed,
      global_test = "MAD", T_obs = NA_real_, p_empirical = NA_real_, alpha = alpha_val,
      decision = "no_aplicable_varianza_nula", status = "zero_variance_skipped",
      resampling_unit = if (rlabel_mode == "track_restricted") "track_id_trajectory" else "system_point",
      window_area_km2 = inp$window_area_km2, r_version = vers$r_version,
      spatstat_version = vers$spatstat_version, get_version = vers$get_version
    )
    next
  }

  Xm <- spatstat.geom::ppp(pts$x_km[fin], pts$y_km[fin], window = W, marks = m_sub, check = FALSE)
  mc_obj <- spatstat.explore::markcorr(Xm, r = r_vals, correction = c("isotropic", "translate"))
  mv_obj <- spatstat.explore::markvario(Xm, r = r_vals, correction = c("isotropic", "translate"))
  km_obj <- spatstat.explore::Kmark(Xm, r = r_vals, correction = c("isotropic", "translate"))

  for (pair in list(list(name = "markcorr", obj = mc_obj), list(name = "markvario", obj = mv_obj), list(name = "Kmark", obj = km_obj))) {
    df_f <- as.data.frame(pair$obj)
    for (ec in c("iso", "trans")) {
      if (!(ec %in% names(df_f))) next
      obs_c <- safe_num(df_f[[ec]])
      if (pair$name == "markcorr") obs_c <- ifelse(is.na(obs_c), NA_real_, pmax(obs_c, 1e-12))
      if (pair$name == "markvario") obs_c <- ifelse(is.na(obs_c), NA_real_, pmax(obs_c, 0.0))
      mark_rows[[length(mark_rows) + 1]] <- data.frame(
        pattern = pat_label,
        mark_col = mcol,
        `function` = pair$name,
        r_km = safe_num(df_f$r),
        obs = obs_c,
        theo = safe_num(df_f$theo),
        lo = rep(NA_real_, nrow(df_f)),
        hi = rep(NA_real_, nrow(df_f)),
        edge_correction = unname(ec_map[ec]),
        rlabel_mode = rlabel_mode,
        stringsAsFactors = FALSE, check.names = FALSE
      )
    }
  }

  # Exact border-corrected Kmark random-labeling MC across all n_all points
  if (mcol == cont_marks[1] && nsim_val >= 1L && length(r_mc) >= 3L && all(fin)) {
    m_mean_sq <- mean(m_sub)^2
    obs_vec_m <- as.numeric(m_sub)
    total_counts_r <- numeric(length(r_mc))
    obs_mprod_r <- numeric(length(r_mc))
    perm_mat <- build_perm_matrix(obs_vec_m, nsim_val, rlabel_mode, if ("track_id" %in% names(pts)) pts$track_id else NULL)
    sim_mprod_r <- matrix(0.0, nrow = length(r_mc), ncol = nsim_val)

    acc_cnt_vec <- numeric(n_all)
    acc_obs_vec <- numeric(n_all)
    acc_sim_mat <- matrix(0.0, nrow = n_all, ncol = nsim_val)
    ones_vec <- rep(1.0, n_all)

    for (b in seq_along(r_mc)) {
      Gb <- G_bins[[b]]
      in_b <- as.numeric(bd_all >= r_mc[b])
      acc_cnt_vec <- acc_cnt_vec + as.numeric(Gb %*% ones_vec)
      total_counts_r[b] <- sum(acc_cnt_vec * in_b)
      acc_obs_vec <- acc_obs_vec + as.numeric(Gb %*% obs_vec_m)
      obs_mprod_r[b] <- sum(obs_vec_m * acc_obs_vec * in_b)
      acc_sim_mat <- acc_sim_mat + as.matrix(Gb %*% perm_mat)
      sim_mprod_r[b, ] <- colSums(perm_mat * acc_sim_mat * in_b)
    }
    valid_c <- total_counts_r > 0
    if (sum(valid_c) >= 3L) {
      ratio_obs <- (obs_mprod_r[valid_c] / total_counts_r[valid_c]) / m_mean_sq
      ratio_sim <- (sim_mprod_r[valid_c, , drop = FALSE] / total_counts_r[valid_c]) / m_mean_sq
      unit_lbl <- if (rlabel_mode == "track_restricted") "track_id_trajectory" else "system_point"
      null_lbl <- if (rlabel_mode == "track_restricted") "track_restricted_rlabel" else "random_labeling"
      mc_res <- eval_mc_curve_suite(
        paste0(pat_label, "_rlabel_", mcol), "Kmark_norm", mcol,
        r_mc[valid_c], ratio_obs, rep(1.0, sum(valid_c)), ratio_sim,
        "border", null_lbl, unit_lbl
      )
      test_records <- c(test_records, mc_res$recs)
    }
  }
}

# 2. Categorical / Binary marks: Kcross, Lcross, pcfcross + degenerate guard
for (ccol in cat_marks) {
  if (!(ccol %in% names(pts))) next
  raw_c <- trimws(tolower(as.character(pts[[ccol]])))
  raw_c[raw_c %in% c("", "na", "nan", "none", "null")] <- NA_character_
  fin <- !is.na(raw_c) & is.finite(pts$x_km) & is.finite(pts$y_km)
  lvls <- raw_c[fin]
  tab <- sort(table(lvls), decreasing = TRUE)

  if (length(tab) < 2L || min(tab) < 30L) {
    min_n_obs <- if (length(tab) >= 1L) as.integer(min(tab)) else 0L
    test_records[[length(test_records) + 1]] <- list(
      test_id = paste0(pat_label, "_", ccol, "_cross_skipped"),
      pattern = pat_label,
      `function` = paste0(ccol, "_degenerate_guard"),
      mark_col = ccol,
      null_model = "clase_degenerada_omitida",
      edge_correction = "none",
      r_range_km = sprintf("[0.00, %.2f]", max(r_vals)),
      M_sims = nsim_val,
      seed = cli$seed,
      global_test = "none",
      T_obs = NA_real_,
      p_empirical = NA_real_,
      alpha = alpha_val,
      decision = "no_aplicable_clase_degenerada",
      status = "degenerate_class_skipped",
      min_class_n = min_n_obs,
      resampling_unit = if (rlabel_mode == "track_restricted") "track_id_trajectory" else "system_point",
      window_area_km2 = inp$window_area_km2,
      r_version = vers$r_version,
      spatstat_version = vers$spatstat_version,
      get_version = vers$get_version
    )
    next
  }

  type_i <- names(tab)[1]
  type_j <- names(tab)[2]
  if ("true" %in% names(tab) && "false" %in% names(tab)) {
    type_i <- "true"
    type_j <- "false"
  }

  Xf <- spatstat.geom::ppp(pts$x_km[fin], pts$y_km[fin], window = W, marks = factor(lvls), check = FALSE)
  Kc <- spatstat.explore::Kcross(Xf, i = type_i, j = type_j, r = r_vals, correction = c("isotropic", "translate", "border"))
  Lc <- spatstat.explore::Lcross(Xf, i = type_i, j = type_j, r = r_vals, correction = c("isotropic", "translate", "border"))

  # Random-labeling global MC on (type_i, type_j) using border-corrected sparse bin matrices
  lo_lc <- NULL; hi_lc <- NULL
  if (nsim_val >= 1L && length(r_mc) >= 3L && all(fin)) {
    u1_obs <- as.numeric(lvls == type_i)
    n_i <- sum(u1_obs)
    n_j <- sum(lvls == type_j)
    P1 <- build_perm_matrix(u1_obs, nsim_val, rlabel_mode, if ("track_id" %in% names(pts)) pts$track_id else NULL)
    P2 <- 1.0 - P1
    u2_obs <- 1.0 - u1_obs

    obs_cross_r <- numeric(length(r_mc))
    sim_cross_r <- matrix(0.0, nrow = length(r_mc), ncol = nsim_val)
    acc_o_vec <- numeric(n_all)
    acc_s_mat <- matrix(0.0, nrow = n_all, ncol = nsim_val)
    for (b in seq_along(r_mc)) {
      Gb <- G_bins[[b]]
      in_b <- as.numeric(bd_all >= r_mc[b])
      acc_o_vec <- acc_o_vec + as.numeric(Gb %*% u2_obs)
      obs_cross_r[b] <- sum(u1_obs * acc_o_vec * in_b)
      acc_s_mat <- acc_s_mat + as.matrix(Gb %*% P2)
      sim_cross_r[b, ] <- colSums(P1 * acc_s_mat * in_b)
    }
    lam_prod_bd <- sapply(seq_along(r_mc), function(b) {
      # Exact eroded-window intensity product scaled by fraction of points inside eroded W
      n_i * (n_j / inp$window_area_km2) * (sum(bd_all >= r_mc[b]) / max(n_all, 1L))
    })
    ok_r <- lam_prod_bd > 1e-9
    if (sum(ok_r) >= 3L) {
      K_obs_mc <- obs_cross_r[ok_r] / lam_prod_bd[ok_r]
      K_sim_mc <- sim_cross_r[ok_r, , drop = FALSE] / lam_prod_bd[ok_r]
      L_obs_mc <- sqrt(pmax(K_obs_mc, 0.0) / pi)
      L_sim_mc <- sqrt(pmax(K_sim_mc, 0.0) / pi)
      unit_lbl <- if (rlabel_mode == "track_restricted") "track_id_trajectory" else "system_point"
      null_lbl <- if (rlabel_mode == "track_restricted") "track_restricted_rlabel" else "random_labeling"
      mc_c <- eval_mc_curve_suite(
        paste0(pat_label, "_rlabel_", ccol), "Lcross", ccol,
        r_mc[ok_r], L_obs_mc, r_mc[ok_r], L_sim_mc,
        "border", null_lbl, unit_lbl
      )
      test_records <- c(test_records, mc_c$recs)
    }
  }

  for (pair in list(list(name = "Kcross", obj = Kc), list(name = "Lcross", obj = Lc))) {
    df_f <- as.data.frame(pair$obj)
    for (ec in c("iso", "trans", "border")) {
      if (!(ec %in% names(df_f))) next
      cross_rows[[length(cross_rows) + 1]] <- data.frame(
        pattern = pat_label, mark_col = ccol, type_i = type_i, type_j = type_j,
        `function` = pair$name, r_km = safe_num(df_f$r),
        obs = safe_num(df_f[[ec]]), theo = safe_num(df_f$theo),
        lo = rep(NA_real_, nrow(df_f)), hi = rep(NA_real_, nrow(df_f)),
        edge_correction = unname(ec_map[ec]), rlabel_mode = rlabel_mode,
        stringsAsFactors = FALSE, check.names = FALSE
      )
    }
  }

  for (ec in c("iso", "trans")) {
    df_k <- as.data.frame(Kc)
    if (!(ec %in% names(df_k))) next
    K_sel <- Kc
    spatstat.explore::fvnames(K_sel, ".y") <- ec
    pc <- spatstat.explore::pcf(K_sel, method = "c")
    df_p <- as.data.frame(pc)
    cross_rows[[length(cross_rows) + 1]] <- data.frame(
      pattern = pat_label, mark_col = ccol, type_i = type_i, type_j = type_j,
      `function` = "pcfcross", r_km = safe_num(df_p$r),
      obs = safe_num(df_p$pcf), theo = safe_num(df_p$theo),
      lo = rep(NA_real_, nrow(df_p)), hi = rep(NA_real_, nrow(df_p)),
      edge_correction = unname(ec_map[ec]), rlabel_mode = rlabel_mode,
      stringsAsFactors = FALSE, check.names = FALSE
    )
  }
}

out_mark <- if (length(mark_rows) > 0) do.call(rbind, mark_rows) else empty_mark_df
out_cross <- if (length(cross_rows) > 0) do.call(rbind, cross_rows) else empty_cross_df

write.csv(out_mark, file.path(cli$output_dir, "mark_functions.csv"), row.names = FALSE)
write.csv(out_cross, file.path(cli$output_dir, "cross_type_functions.csv"), row.names = FALSE)
writeLines(jsonlite::toJSON(test_records, na = "null", auto_unbox = TRUE, pretty = TRUE),
           file.path(cli$output_dir, "marked_test_summary.json"))
