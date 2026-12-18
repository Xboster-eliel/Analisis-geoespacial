import { describe, expect, it } from "vitest";
import { IS_STATIC_MODE, resolveApiUrl, resolveAssetUrl } from "../api/client";

describe("Static GitHub Pages URL resolver", () => {
  it("defaults to dynamic server mode under Vitest", () => {
    expect(IS_STATIC_MODE).toBe(false);
    expect(resolveApiUrl("/api/overview")).toBe("/api/overview");
    expect(resolveAssetUrl("/api/maps/basemap-satellite.jpg")).toBe(
      "/api/maps/basemap-satellite.jpg"
    );
  });

  it("maps all API, basemap, export, figure, and report URLs cleanly in static mode", () => {
    expect(resolveApiUrl("/api/overview", true)).toBe(
      "./static-api/overview.json"
    );
    expect(resolveApiUrl("/api/sensitivity?axis=eje4_dbscan_params", true)).toBe(
      "./static-api/sensitivity/all.json"
    );
    expect(resolveApiUrl("/api/maps/kde/P1_kde_diggle_h25", true)).toBe(
      "./static-api/maps/kde/P1_kde_diggle_h25.json"
    );
    expect(
      resolveApiUrl("/api/parametric/second-order?dataset=P5&fn=L", true)
    ).toBe("./static-api/parametric/second-order/P5_L.json");
    expect(resolveApiUrl("/api/areal/exploratory?dataset=P6_2", true)).toBe(
      "./static-api/areal/exploratory/P6_2.json"
    );
    expect(resolveApiUrl("/api/surface/kriging?dataset=P3", true)).toBe(
      "./static-api/surface/kriging/P3.json"
    );
    expect(resolveApiUrl("/api/surface/gp?dataset=P1", true)).toBe(
      "./static-api/surface/gp/P1.json"
    );
    expect(resolveApiUrl("/api/replay/catalog", true)).toBe(
      "./static-api/replay/catalog.json"
    );
    expect(resolveApiUrl("/api/replay/year/2013", true)).toBe(
      "./static-api/replay/year/2013.json"
    );

    expect(resolveAssetUrl("/api/maps/basemap-satellite.jpg", true)).toBe(
      "./static-api/maps/basemap-satellite.jpg"
    );
    expect(resolveAssetUrl("/api/maps/basemap-labels.png", true)).toBe(
      "./static-api/maps/basemap-labels.png"
    );
    expect(
      resolveAssetUrl("/api/export/centrography_summary.csv", true)
    ).toBe("./static-api/export/centrography_summary.csv");
    expect(resolveAssetUrl("/figures/fig01_dominio_ventana_w.svg", true)).toBe(
      "./figures/fig01_dominio_ventana_w.svg"
    );
    expect(
      resolveAssetUrl("/reports/libro_patrones_puntos_mcs_parte_01.pdf", true)
    ).toBe("./reports/libro_patrones_puntos_mcs_parte_01.pdf");
  });
});
