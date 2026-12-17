# Edge-corrected second-order functions (G, F, J, K, L, pcf, Kinhom, Linhom, pcfinhom)
# and formal global Monte Carlo inference (MAD, DCLF, GET) via spatstat & GET.

get_script_dir <- function() {
  cmd_args <- commandArgs(trailingOnly = FALSE)
  file_arg <- cmd_args[grepl("^--file=", cmd_args)]
  if (length(file_arg) > 0) {
    return(dirname(normalizePath(sub("^--file=", "", file_arg[1]))))
  }
  return("r_scripts")
}

source(file.path(get_script_dir(), "common_io.R"))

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
n_r <- if (!is.null(cfg$n_r)) as.integer(cfg$n_r) else 61L
bw_bg_km <- if (!is.null(cfg$bw_bg_km)) as.numeric(cfg$bw_bg_km) else 130.0
skip_global_tests <- isTRUE(cfg$skip_global_tests)

rmax_limit <- spatstat.explore::rmax.rule("K", W)
r_max_use <- min(r_max_req, rmax_limit)
if (!is.finite(r_max_use) || r_max_use <= 0) {
  r_max_use <- rmax_limit
}
r_vals <- seq(0, r_max_use, length.out = max(n_r, 11L))

if (nrow(pts) < 5) {
  empty_curves <- data.frame(
    pattern = character(0),
    `function` = character(0),
    r_km = numeric(0),
    obs = numeric(0),
    theo = numeric(0),
    lo = numeric(0),
    hi = numeric(0),
    edge_correction = character(0),
    null_model = character(0),
    stringsAsFactors = FALSE,
    check.names = FALSE
  )
  write.csv(empty_curves, file.path(cli$output_dir, "second_order_curves.csv"), row.names = FALSE)
  diag_rec <- list(list(
    test_id = paste0(pat_label, "_insufficient_n"),
    pattern = pat_label,
    `function` = "G/F/J/K/L",
    null_model = "CSR",
    edge_correction = "km",
    r_range_km = sprintf("[0, %.2f]", r_max_use),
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
             file.path(cli$output_dir, "test_summary.json"))
  quit(status = 0)
}

X <- spatstat.geom::ppp(pts$x_km, pts$y_km, window = W, check = FALSE)

safe_num <- function(v) {
  out <- as.numeric(v)
  out[!is.finite(out)] <- NA_real_
  out
}

build_curve_rows <- function(fv_obj, fn_name, corrs, null_name, lo_vec = NULL, hi_vec = NULL) {
  df_fv <- as.data.frame(fv_obj)
  keep_r <- which(df_fv$r <= r_max_use + 1e-9)
  df_fv <- df_fv[keep_r, , drop = FALSE]
  r_col <- df_fv$r
  theo_col <- if ("theo" %in% names(df_fv)) safe_num(df_fv$theo) else rep(NA_real_, length(r_col))
  lo_use <- if (is.null(lo_vec)) rep(NA_real_, length(r_col)) else safe_num(lo_vec[keep_r])
  hi_use <- if (is.null(hi_vec)) rep(NA_real_, length(r_col)) else safe_num(hi_vec[keep_r])
  out_list <- list()
  for (ec in corrs) {
    if (!(ec %in% names(df_fv))) next
    out_list[[length(out_list) + 1]] <- data.frame(
      pattern = pat_label,
      `function` = fn_name,
      r_km = safe_num(r_col),
      obs = safe_num(df_fv[[ec]]),
      theo = theo_col,
      lo = lo_use,
      hi = hi_use,
      edge_correction = ec,
      null_model = null_name,
      stringsAsFactors = FALSE,
      check.names = FALSE
    )
  }
  do.call(rbind, out_list)
}

build_pcf_rows_from_K <- function(K_fv, fn_name, null_name) {
  out_list <- list()
  for (ec in c("iso", "trans")) {
    df_k <- as.data.frame(K_fv)
    if (!(ec %in% names(df_k))) next
    K_sel <- K_fv
    spatstat.explore::fvnames(K_sel, ".y") <- ec
    pcf_res <- spatstat.explore::pcf(K_sel, method = "c")
    df_p <- as.data.frame(pcf_res)
    df_p <- df_p[df_p$r <= r_max_use + 1e-9, , drop = FALSE]
    out_list[[length(out_list) + 1]] <- data.frame(
      pattern = pat_label,
      `function` = fn_name,
      r_km = safe_num(df_p$r),
      obs = safe_num(df_p$pcf),
      theo = safe_num(df_p$theo),
      lo = rep(NA_real_, nrow(df_p)),
      hi = rep(NA_real_, nrow(df_p)),
      edge_correction = ec,
      null_model = null_name,
      stringsAsFactors = FALSE,
      check.names = FALSE
    )
  }
  do.call(rbind, out_list)
}

# 1. Homogeneous first- and second-order summary functions with verified edge corrections
G_obj <- spatstat.explore::Gest(X, correction = c("km", "rs"))
F_obj <- spatstat.explore::Fest(X, correction = c("km", "rs"))
J_obj <- spatstat.explore::Jest(X, correction = c("km", "han", "rs"))
K_obj <- spatstat.explore::Kest(X, r = r_vals, correction = c("isotropic", "translate", "border"))
L_obj <- spatstat.explore::Lest(X, r = r_vals, correction = c("isotropic", "translate", "border"))
pcf_hom_df <- build_pcf_rows_from_K(K_obj, "pcf", "CSR_homogeneo")

# 2. Inhomogeneous intensity & second-order functions
if ("lambda_hat" %in% names(pts)) {
  lam_pts <- pmax(as.numeric(pts$lambda_hat), 1e-12)
  lam_bg <- spatstat.explore::density.ppp(X, sigma = bw_bg_km, edge = TRUE, diggle = TRUE)
} else {
  lam_pts_raw <- as.numeric(spatstat.explore::density.ppp(
    X, sigma = bw_bg_km, at = "points", leaveoneout = TRUE, diggle = TRUE
  ))
  lam_pts <- pmax(lam_pts_raw, 1e-12)
  lam_bg <- spatstat.explore::density.ppp(X, sigma = bw_bg_km, edge = TRUE, diggle = TRUE)
}
lam_im <- lam_bg
lam_im$v <- pmax(lam_im$v, 1e-12)

K_inhom_obj <- spatstat.explore::Kinhom(X, lambda = lam_pts, r = r_vals, correction = c("isotropic", "translate", "border"))
L_inhom_obj <- spatstat.explore::Linhom(X, lambda = lam_pts, r = r_vals, correction = c("isotropic", "translate", "border"))
pcf_inhom_df <- build_pcf_rows_from_K(K_inhom_obj, "pcfinhom", "IPP_inhomogeneo")

# 3. Pointwise envelopes & formal global tests (MAD, DCLF, GET)
test_records <- list()
L_lo_hom <- NULL; L_hi_hom <- NULL
L_lo_inhom <- NULL; L_hi_inhom <- NULL

make_test_rec <- function(tid, fn_label, null_label, ec_label, gname, t_obs, p_val) {
  dec <- if (p_val <= alpha_val) "se rechaza H0" else "no se rechaza H0"
  list(
    test_id = tid,
    pattern = pat_label,
    `function` = fn_label,
    null_model = null_label,
    edge_correction = ec_label,
    r_range_km = sprintf("[0.00, %.2f]", max(r_vals)),
    M_sims = nsim_val,
    seed = cli$seed,
    global_test = gname,
    T_obs = as.numeric(unlist(t_obs))[1],
    p_empirical = as.numeric(unlist(p_val))[1],
    alpha = alpha_val,
    decision = dec,
    window_area_km2 = inp$window_area_km2,
    r_version = vers$r_version,
    spatstat_version = vers$spatstat_version,
    get_version = vers$get_version
  )
}

run_global_from_sim_matrix <- function(r_vec, obs_vec, theo_vec, sim_mat, fn_label, null_label, ec_label, test_prefix) {
  valid_r <- which(is.finite(obs_vec) & is.finite(theo_vec) & apply(sim_mat, 1, function(row) all(is.finite(row))))
  obs_v <- obs_vec[valid_r]
  theo_v <- theo_vec[valid_r]
  sm_v <- sim_mat[valid_r, , drop = FALSE]
  r_v <- r_vec[valid_r]
  m_sims <- ncol(sm_v)

  # MAD statistic
  t_obs_mad <- max(abs(obs_v - theo_v))
  t_sim_mad <- apply(abs(sm_v - theo_v), 2, max)
  p_mad <- (1.0 + sum(t_sim_mad >= t_obs_mad - 1e-12)) / (m_sims + 1.0)

  # DCLF integral statistic
  dr <- if (length(r_v) > 1) mean(diff(r_v)) else 1.0
  t_obs_dclf <- sum((obs_v - theo_v)^2) * dr
  t_sim_dclf <- colSums((sm_v - theo_v)^2) * dr
  p_dclf <- (1.0 + sum(t_sim_dclf >= t_obs_dclf - 1e-12)) / (m_sims + 1.0)

  recs <- list(
    make_test_rec(paste0(test_prefix, "_mad"), fn_label, null_label, ec_label, "MAD", t_obs_mad, p_mad),
    make_test_rec(paste0(test_prefix, "_dclf"), fn_label, null_label, ec_label, "DCLF", t_obs_dclf, p_dclf)
  )

  lo_out <- apply(sm_v, 1, quantile, probs = 0.025, names = FALSE)
  hi_out <- apply(sm_v, 1, quantile, probs = 0.975, names = FALSE)

  if (requireNamespace("GET", quietly = TRUE) && m_sims >= 39L) {
    cs <- GET::create_curve_set(list(r = r_v, obs = obs_v, sim_m = sm_v))
    ge <- tryCatch(GET::global_envelope_test(cs, type = "erl"), error = function(e) NULL)
    if (!is.null(ge)) {
      p_get <- as.numeric(attr(ge, "p"))
      if (length(p_get) == 1 && is.finite(p_get)) {
        recs[[length(recs) + 1]] <- make_test_rec(
          paste0(test_prefix, "_get_erl"), fn_label, null_label, ec_label, "GET_erl", t_obs_mad, p_get
        )
        df_ge <- as.data.frame(ge)
        if (nrow(df_ge) == length(obs_vec)) {
          lo_out <- df_ge$lo
          hi_out <- df_ge$hi
        } else {
          lo_full <- rep(NA_real_, length(obs_vec))
          hi_full <- rep(NA_real_, length(obs_vec))
          lo_full[valid_r] <- df_ge$lo
          hi_full[valid_r] <- df_ge$hi
          lo_out <- lo_full
          hi_out <- hi_full
        }
      }
    }
  }
  list(recs = recs, lo = lo_out, hi = hi_out)
}

run_global_suite_env <- function(env_obj, fn_label, null_label, ec_label, test_prefix) {
  recs <- list()
  mad_res <- spatstat.explore::mad.test(env_obj, use.theory = TRUE, verbose = FALSE)
  dclf_res <- spatstat.explore::dclf.test(env_obj, use.theory = TRUE, verbose = FALSE)
  recs[[1]] <- make_test_rec(paste0(test_prefix, "_mad"), fn_label, null_label, ec_label, "MAD", mad_res$statistic, mad_res$p.value)
  recs[[2]] <- make_test_rec(paste0(test_prefix, "_dclf"), fn_label, null_label, ec_label, "DCLF", dclf_res$statistic, dclf_res$p.value)
  if (requireNamespace("GET", quietly = TRUE) && nsim_val >= 39L) {
    get_res <- tryCatch(GET::global_envelope_test(env_obj, type = "erl"), error = function(e) NULL)
    if (!is.null(get_res)) {
      p_get <- as.numeric(attr(get_res, "p"))
      if (length(p_get) == 1 && is.finite(p_get)) {
        recs[[3]] <- make_test_rec(paste0(test_prefix, "_get_erl"), fn_label, null_label, ec_label, "GET_erl", mad_res$statistic, p_get)
      }
    }
  }
  recs
}

if (!skip_global_tests && nsim_val >= 1L) {
  if (nsim_val >= 100L && nrow(pts) >= 500L) {
    n_cores <- parallel::detectCores(logical = TRUE)
    n_workers <- min(7L, max(1L, if (is.na(n_cores)) 4L else as.integer(n_cores) - 1L))
    cl <- parallel::makeCluster(n_workers)
    on.exit(parallel::stopCluster(cl), add = TRUE)
    invisible(parallel::clusterEvalQ(cl, suppressPackageStartupMessages({
      library(spatstat.geom)
      library(spatstat.random)
      library(spatstat.explore)
    })))
    n_pts <- nrow(pts)
    base_seed_hom <- as.integer(cli$seed)
    parallel::clusterExport(cl, c("W", "r_vals", "n_pts", "lam_im", "base_seed_hom"), envir = environment())

    # Parallel deterministic homogeneous CSR Lest(border)
    sim_list_hom <- parallel::parLapply(cl, seq_len(nsim_val), function(k) {
      set.seed(base_seed_hom + as.integer(k) * 10007L)
      Y <- spatstat.random::runifpoint(n_pts, win = W)
      as.numeric(spatstat.explore::Lest(Y, r = r_vals, correction = "border")$border)
    })
    sim_mat_hom <- do.call(cbind, sim_list_hom)
    df_l_hom <- as.data.frame(L_obj)
    hom_out <- run_global_from_sim_matrix(
      df_l_hom$r, df_l_hom$border, df_l_hom$theo, sim_mat_hom,
      "L", "CSR_homogeneo", "border", paste0(pat_label, "_L_hom")
    )
    L_lo_hom <- hom_out$lo
    L_hi_hom <- hom_out$hi
    test_records <- c(test_records, hom_out$recs)

    # Parallel deterministic inhomogeneous IPP Linhom(border)
    sim_list_inhom <- parallel::parLapply(cl, seq_len(nsim_val), function(k) {
      set.seed(base_seed_hom + 500000L + as.integer(k) * 10007L)
      Y <- spatstat.random::rpoispp(lam_im)
      as.numeric(spatstat.explore::Linhom(Y, lambda = lam_im, r = r_vals, correction = "border")$border)
    })
    sim_mat_inhom <- do.call(cbind, sim_list_inhom)
    # Compare against Linhom(X, lambda = lam_im, correction = "border") for exact same reference intensity
    L_inhom_ref <- spatstat.explore::Linhom(X, lambda = lam_im, r = r_vals, correction = "border")
    df_l_inh <- as.data.frame(L_inhom_ref)
    inhom_out <- run_global_from_sim_matrix(
      df_l_inh$r, df_l_inh$border, df_l_inh$theo, sim_mat_inhom,
      "Linhom", "IPP_inhomogeneo", "border", paste0(pat_label, "_L_inhom")
    )
    L_lo_inhom <- inhom_out$lo
    L_hi_inhom <- inhom_out$hi
    test_records <- c(test_records, inhom_out$recs)

    parallel::stopCluster(cl)
    on.exit(NULL, add = FALSE)
  } else {
    env_L_hom <- spatstat.explore::envelope(
      X, fun = spatstat.explore::Lest, nsim = nsim_val,
      funargs = list(correction = "translate"), r = r_vals, savefuns = TRUE, verbose = FALSE
    )
    L_lo_hom <- env_L_hom$lo
    L_hi_hom <- env_L_hom$hi
    test_records <- c(
      test_records,
      run_global_suite_env(env_L_hom, "L", "CSR_homogeneo", "translate", paste0(pat_label, "_L_hom"))
    )

    if (nrow(pts) >= 25L) {
      sim_ipp <- spatstat.random::rpoispp(lam_im, nsim = nsim_val)
      env_L_inhom <- spatstat.explore::envelope(
        X, fun = spatstat.explore::Linhom, simulate = sim_ipp, nsim = nsim_val,
        funargs = list(lambda = lam_im, correction = "translate"), r = r_vals, savefuns = TRUE, verbose = FALSE
      )
      L_lo_inhom <- env_L_inhom$lo
      L_hi_inhom <- env_L_inhom$hi
      test_records <- c(
        test_records,
        run_global_suite_env(env_L_inhom, "Linhom", "IPP_inhomogeneo", "translate", paste0(pat_label, "_L_inhom"))
      )
    }
  }
}

curves_df <- rbind(
  build_curve_rows(G_obj, "G", c("km", "rs"), "CSR_homogeneo"),
  build_curve_rows(F_obj, "F", c("km", "rs"), "CSR_homogeneo"),
  build_curve_rows(J_obj, "J", c("km", "han", "rs"), "CSR_homogeneo"),
  build_curve_rows(K_obj, "K", c("iso", "trans", "border"), "CSR_homogeneo"),
  build_curve_rows(L_obj, "L", c("iso", "trans", "border"), "CSR_homogeneo", L_lo_hom, L_hi_hom),
  pcf_hom_df,
  build_curve_rows(K_inhom_obj, "Kinhom", c("iso", "trans", "border"), "IPP_inhomogeneo"),
  build_curve_rows(L_inhom_obj, "Linhom", c("iso", "trans", "border"), "IPP_inhomogeneo", L_lo_inhom, L_hi_inhom),
  pcf_inhom_df
)

ec_map <- c(iso = "isotropic", trans = "translate", border = "border", km = "km", han = "han", rs = "rs")
curves_df$edge_correction <- ifelse(
  curves_df$edge_correction %in% names(ec_map),
  unname(ec_map[curves_df$edge_correction]),
  curves_df$edge_correction
)

write.csv(curves_df, file.path(cli$output_dir, "second_order_curves.csv"), row.names = FALSE)
writeLines(jsonlite::toJSON(test_records, na = "null", auto_unbox = TRUE, pretty = TRUE),
           file.path(cli$output_dir, "test_summary.json"))
