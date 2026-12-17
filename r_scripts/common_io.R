# Common CLI, WKT->owin, and validation helpers for reproducible R/spatstat scripts.

suppressPackageStartupMessages({
  library(spatstat)
  library(jsonlite)
})

parse_cli_args <- function() {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) < 3) {
    stop("Se requieren 3 argumentos posicionales: <input_dir> <output_dir> <seed>.")
  }
  input_dir <- args[1]
  output_dir <- args[2]
  seed_raw <- trimws(args[3])

  if (!nzchar(seed_raw) || !grepl("^-?[0-9]+$", seed_raw)) {
    stop(sprintf("Semilla invalida o ausente: '%s'. Se requiere entero.", seed_raw))
  }
  seed_int <- suppressWarnings(as.integer(seed_raw))
  if (is.na(seed_int)) {
    stop(sprintf("No se pudo convertir la semilla '%s' a entero de 32 bits.", seed_raw))
  }
  if (!dir.exists(input_dir)) {
    stop(sprintf("El directorio de entrada no existe: %s", input_dir))
  }
  if (!dir.exists(output_dir)) {
    dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  }

  list(input_dir = input_dir, output_dir = output_dir, seed = seed_int)
}

signed_ring_area <- function(x, y) {
  n <- length(x)
  if (n < 3) return(0.0)
  j <- c(2:n, 1)
  0.5 * sum(x * y[j] - x[j] * y)
}

parse_wkt_polygon_owin <- function(wkt_str) {
  txt <- trimws(wkt_str)
  if (!grepl("^POLYGON\\s*\\(\\(", txt, ignore.case = TRUE)) {
    stop("Se esperaba un WKT de tipo POLYGON ((...)) para construir owin.")
  }
  inner <- sub("^POLYGON\\s*\\(\\((.*)\\)\\)\\s*$", "\\1", txt, ignore.case = TRUE, perl = TRUE)
  ring_strs <- strsplit(inner, "\\)\\s*,\\s*\\(", perl = TRUE)[[1]]
  poly_list <- list()

  for (idx in seq_along(ring_strs)) {
    pairs <- trimws(strsplit(ring_strs[idx], ",")[[1]])
    coords <- do.call(rbind, lapply(pairs, function(p) {
      vals <- suppressWarnings(as.numeric(strsplit(trimws(p), "\\s+")[[1]]))
      if (length(vals) < 2 || any(!is.finite(vals[1:2]))) {
        stop("Coordenada no valida en WKT de ventana W.")
      }
      vals[1:2]
    }))
    # Remove duplicated closing vertex for spatstat owin polygon rings
    if (nrow(coords) >= 2 &&
        all(abs(coords[1, ] - coords[nrow(coords), ]) < 1e-12)) {
      coords <- coords[-nrow(coords), , drop = FALSE]
    }
    if (nrow(coords) < 3) {
      stop("Anillo poligonal degenerado (<3 vertices) en ventana W.")
    }
    sa <- signed_ring_area(coords[, 1], coords[, 2])
    if (idx == 1 && sa < 0) {
      coords <- coords[nrow(coords):1, , drop = FALSE]
    } else if (idx > 1 && sa > 0) {
      coords <- coords[nrow(coords):1, , drop = FALSE]
    }
    poly_list[[idx]] <- list(x = coords[, 1], y = coords[, 2])
  }

  W <- spatstat.geom::owin(poly = poly_list)
  if (spatstat.geom::area.owin(W) <= 0) {
    stop("La ventana owin construida tiene area <= 0.")
  }
  W
}

load_bridge_inputs <- function(input_dir) {
  pts_path <- file.path(input_dir, "points.csv")
  wkt_path <- file.path(input_dir, "window.wkt")
  cfg_path <- file.path(input_dir, "config.json")

  if (!file.exists(pts_path)) stop(sprintf("Falta archivo requerido: %s", pts_path))
  if (!file.exists(wkt_path)) stop(sprintf("Falta archivo requerido: %s", wkt_path))
  if (!file.exists(cfg_path)) stop(sprintf("Falta archivo requerido: %s", cfg_path))

  pts <- read.csv(pts_path, stringsAsFactors = FALSE)
  if (!all(c("x_km", "y_km") %in% names(pts))) {
    stop("points.csv debe incluir las columnas x_km y y_km.")
  }
  wkt_txt <- paste(readLines(wkt_path, warn = FALSE, encoding = "UTF-8"), collapse = " ")
  W <- parse_wkt_polygon_owin(wkt_txt)
  cfg <- jsonlite::fromJSON(cfg_path, simplifyVector = TRUE)

  if (nrow(pts) > 0) {
    if (any(!is.finite(pts$x_km)) || any(!is.finite(pts$y_km))) {
      stop("Coordenadas no finitas en points.csv.")
    }
    inside_flags <- spatstat.geom::inside.owin(pts$x_km, pts$y_km, W)
    if (!all(inside_flags)) {
      n_out <- sum(!inside_flags)
      stop(sprintf("Se detectaron %d puntos estrictamente fuera de la ventana W.", n_out))
    }
  }

  if ("lambda_hat" %in% names(pts)) {
    if (any(!is.finite(pts$lambda_hat)) || any(pts$lambda_hat <= 0)) {
      stop("Se rechazaron valores no positivos o no finitos en lambda_hat.")
    }
  }

  pat_name <- if (!is.null(cfg$pattern)) toupper(as.character(cfg$pattern)) else "UNKNOWN"
  null_name <- if (!is.null(cfg$null_model)) tolower(as.character(cfg$null_model)) else ""
  if (pat_name == "P4" && grepl("csr_independent", null_name, fixed = TRUE)) {
    stop("El modelo nulo CSR_independent esta prohibido sobre P4 por pseudorreplicacion intra-trayectoria.")
  }

  list(pts = pts, W = W, cfg = cfg, window_area_km2 = spatstat.geom::area.owin(W))
}

get_runtime_versions <- function() {
  get_ver <- tryCatch(as.character(packageVersion("GET")), error = function(e) "unavailable")
  list(
    r_version = R.version.string,
    spatstat_version = as.character(packageVersion("spatstat")),
    get_version = get_ver
  )
}
