# Reproducible KDE bandwidth selection in spatstat (bw.diggle, bw.CvL, bw.scott).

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
vers <- get_runtime_versions()

if (nrow(pts) < 5) {
  out <- list(
    status = "insufficient_n",
    n_points = nrow(pts),
    window_area_km2 = inp$window_area_km2,
    seed = cli$seed,
    r_version = vers$r_version,
    spatstat_version = vers$spatstat_version
  )
  writeLines(jsonlite::toJSON(out, auto_unbox = TRUE, pretty = TRUE),
             file.path(cli$output_dir, "bandwidths.json"))
  quit(status = 0)
}

X <- spatstat.geom::ppp(pts$x_km, pts$y_km, window = W, check = FALSE)

bw_diggle_val <- tryCatch(as.numeric(spatstat.explore::bw.diggle(X)), error = function(e) NA_real_)
bw_cvl_val <- tryCatch(as.numeric(spatstat.explore::bw.CvL(X)), error = function(e) NA_real_)
bw_scott_vec <- tryCatch(as.numeric(spatstat.explore::bw.scott(X)), error = function(e) c(NA_real_, NA_real_))
bw_scott_iso <- if (all(is.finite(bw_scott_vec))) sqrt(mean(bw_scott_vec^2)) else NA_real_

out <- list(
  status = "ok",
  n_points = nrow(pts),
  window_area_km2 = inp$window_area_km2,
  bw_diggle_km = bw_diggle_val,
  bw_cvl_km = bw_cvl_val,
  bw_scott_x_km = bw_scott_vec[1],
  bw_scott_y_km = bw_scott_vec[2],
  bw_scott_iso_km = bw_scott_iso,
  seed = cli$seed,
  r_version = vers$r_version,
  spatstat_version = vers$spatstat_version
)
writeLines(jsonlite::toJSON(out, auto_unbox = TRUE, pretty = TRUE),
           file.path(cli$output_dir, "bandwidths.json"))
