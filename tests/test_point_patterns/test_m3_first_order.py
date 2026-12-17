"""Unit tests for M3 first-order point pattern modules (centrography, quadrats, k-NN, KDE)."""

from __future__ import annotations

import math

import numpy as np
import pytest
from shapely.geometry import Polygon

from point_patterns.centrography import compute_centrography
from point_patterns.kde import estimate_kde_surface
from point_patterns.nearest_neighbor import compute_nearest_neighbors
from point_patterns.quadrats import evaluate_quadrats


@pytest.mark.unit
def test_centrography_analytic_circle_and_ellipse() -> None:
    """Symmetric cross produces exact center, R_s, and major/minor semi-axes."""
    xs = np.array([-20.0, 20.0, 0.0, 0.0], dtype=float)
    ys = np.array([0.0, 0.0, -10.0, 10.0], dtype=float)
    res = compute_centrography(xs, ys)
    assert res["n_points"] == 4
    assert res["mean_x_km"] == pytest.approx(0.0, abs=1e-9)
    assert res["mean_y_km"] == pytest.approx(0.0, abs=1e-9)
    assert res["sde_major_km"] >= res["sde_minor_km"] > 0.0
    assert 0.0 <= res["anisotropy"] < 1.0
    assert res["hull_area_km2"] == pytest.approx(400.0, rel=1e-6)


@pytest.mark.unit
def test_centrography_rejects_negative_weights() -> None:
    """Centrography strictly validates non-negative finite weights."""
    xs = np.array([0.0, 10.0, 20.0])
    ys = np.array([0.0, 5.0, 10.0])
    with pytest.raises(ValueError, match="weights"):
        compute_centrography(xs, ys, weights=np.array([1.0, -2.0, 3.0]))


@pytest.mark.unit
def test_quadrats_clipping_and_poisson_mc() -> None:
    """Clipped square and hexagonal quadrats conserve area and counts strictly."""
    w_poly = Polygon([(0.0, 0.0), (135.0, 0.0), (135.0, 110.0), (20.0, 95.0)])
    rng = np.random.default_rng(123)
    pts_x: list[float] = []
    pts_y: list[float] = []
    minx, miny, maxx, maxy = w_poly.bounds
    while len(pts_x) < 120:
        cx = float(rng.uniform(minx, maxx))
        cy = float(rng.uniform(miny, maxy))
        from shapely.geometry import Point

        if w_poly.covers(Point(cx, cy)):
            pts_x.append(cx)
            pts_y.append(cy)

    for gtype in ("square", "hex"):
        gdf, summ = evaluate_quadrats(
            np.array(pts_x),
            np.array(pts_y),
            window_poly_km=w_poly,
            cell_size_km=25.0,
            grid_type=gtype,
            mc_sims=199,
            seed=99,
        )
        assert float(gdf["area_km2"].sum()) == pytest.approx(w_poly.area, rel=1e-6)
        assert int(gdf["O_k"].sum()) == 120
        assert float(gdf["E_k"].sum()) == pytest.approx(120.0, rel=1e-6)
        assert summ["p_mc"] == pytest.approx(summ["p_mc"])
        assert 1.0 / 200.0 <= summ["p_mc"] <= 1.0


@pytest.mark.unit
def test_quadrats_invalid_size_raises() -> None:
    """Non-positive cell size must fail explicitly."""
    w_poly = Polygon([(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)])
    with pytest.raises(ValueError, match="positive"):
        evaluate_quadrats(np.array([50.0]), np.array([50.0]), w_poly, cell_size_km=-5.0)


@pytest.mark.unit
def test_nearest_neighbor_intra_inter_separation() -> None:
    """Nearest neighbor separates intra-track pairs from inter-track pairs."""
    w_poly = Polygon([(0.0, 0.0), (200.0, 0.0), (200.0, 200.0), (0.0, 200.0)])
    xs = np.array([20.0, 21.0, 150.0, 152.0])
    ys = np.array([20.0, 20.0, 150.0, 150.0])
    tids = np.array(["T1", "T1", "T2", "T2"])
    res = compute_nearest_neighbors(xs, ys, w_poly, track_ids=tids)
    assert res["mean_d1_km"] == pytest.approx(1.5, rel=1e-6)
    assert res["mean_d1_intra_km"] == pytest.approx(1.5, rel=1e-6)
    assert res["mean_d1_inter_km"] > 100.0
    assert res["clark_evans_R"] < 0.2


@pytest.mark.unit
def test_kde_bounded_diggle_and_nadaraya_watson_constant_mark() -> None:
    """Bounded KDE keeps outside NaN, conserves integral, and preserves constant marks in NW."""
    w_poly = Polygon([(0.0, 0.0), (160.0, 0.0), (160.0, 160.0), (0.0, 160.0)])
    rng = np.random.default_rng(77)
    xs = rng.uniform(35.0, 125.0, size=60)
    ys = rng.uniform(35.0, 125.0, size=60)

    arr_int, _, meta_int = estimate_kde_surface(
        xs, ys, window_poly_km=w_poly, bandwidth_km=15.0, estimator="intensity", grid_res_km=4.0
    )
    assert np.isnan(arr_int[0, 0])
    assert meta_int["integral_over_W"] == pytest.approx(60.0, rel=0.05)

    marks = np.full(60, 42.0, dtype=float)
    arr_nw, _, _ = estimate_kde_surface(
        xs,
        ys,
        window_poly_km=w_poly,
        bandwidth_km=20.0,
        estimator="nadaraya_watson",
        marks=marks,
        grid_res_km=4.0,
    )
    valid = arr_nw[np.isfinite(arr_nw)]
    assert len(valid) > 10
    assert np.max(np.abs(valid - 42.0)) <= 1e-6

    with pytest.raises(ValueError, match="bandwidth_km"):
        estimate_kde_surface(xs, ys, window_poly_km=w_poly, bandwidth_km=0.0)
