"""Generador de placas matemáticas de alta nitidez (matplotlib mathtext a 300 DPI + PDF)."""
from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from data_loader import PALETTE, save_dual


def _render_plate(stem: str, title: str, blocks: list[tuple[str, str, str, str]], footer: str) -> str:
    fig, ax = plt.subplots(figsize=(12.4, 5.65))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    n = len(blocks)
    top = 0.93
    step = 0.90 / max(n, 1)
    for idx, (name, formula, variables, ref) in enumerate(blocks):
        y1 = top - idx * step
        y0 = y1 - step + 0.028
        box = FancyBboxPatch((0.015, y0), 0.97, y1 - y0 - 0.008, boxstyle="round,pad=0.008,rounding_size=0.014",
                             fc="#F8FAFC", ec=PALETTE["border"], lw=1.2, zorder=1)
        ax.add_patch(box)
        ax.text(0.03, y1 - 0.018, name, ha="left", va="top", fontsize=8.1, fontweight="bold", color=PALETTE["navy"])
        ax.text(0.97, y1 - 0.018, ref, ha="right", va="top", fontsize=6.9, style="italic", color=PALETTE["muted"])
        ax.text(0.50, (y1 + y0) / 2.0 - 0.004, formula, ha="center", va="center", fontsize=10.1, color="#0F172A")
        ax.text(0.03, y0 + 0.010, variables, ha="left", va="bottom", fontsize=6.9, color=PALETTE["slate"])
    ax.set_title(title, fontsize=10.2, fontweight="bold", color=PALETTE["navy"], pad=6)
    save_dual(fig, stem, footer=footer)
    return stem


def gen_equation_plates() -> list[str]:
    generated: list[str] = []

    generated.append(_render_plate(
        "eq_plate_01_points_glm",
        "Ecuaciones Fundamentales · Soporte I (Procesos Puntuales) y Familia GLM",
        [
            ("1. KDE de Diggle (h) y Nadaraya–Watson",
             r"$\hat{\lambda}_{\mathrm{Diggle}}(s) = \sum_{i=1}^{n} \frac{K_h(s-s_i)}{e_h(s_i)}, \qquad \hat{m}_{\mathrm{NW}}(s) = \frac{\sum_{i=1}^{n} K_h(s-s_i)\, m_i}{\sum_{i=1}^{n} K_h(s-s_i)}$",
             "s ∈ W (km); K_h: núcleo gaussiano; e_h(s_i): corrección de borde dentro de W; m_i: marca física (P_max, área, duración).",
             "Diggle (1985); Baddeley (2014)"),
            ("2. Clark–Evans (Donnelly) y Función L(d) de Ripley",
             r"$R = \frac{\bar{d}_1}{\mathbb{E}[d_1]_{\mathrm{Don}}}, \quad \mathbb{E}[d_1]_{\mathrm{Don}} = \frac{1}{2}\sqrt{\frac{|W|}{n}} + \left(0.0514 + \frac{0.041}{\sqrt{n}}\right)\frac{|\partial W|}{n}; \quad L(d) = \sqrt{\frac{K(d)}{\pi}}$",
             "d̄_1: distancia media al 1er vecino (km); |W|=296,021.12 km²; |∂W|=2,189.80 km; K(d): función de segundo orden.",
             "Ripley (1976); Donnelly (1978)"),
            ("3. Familia GLM (Logit, Poisson, NB2) con Offset Areal",
             r"$g(\mu_i) = \beta_0 + \sum_{m=1}^{p} \beta_m x_{im} + \ln(A_i); \qquad \mathrm{Var}_{\mathrm{Pois}}(Y_i) = \mu_i, \quad \mathrm{Var}_{\mathrm{NB2}}(Y_i) = \mu_i + \alpha\,\mu_i^2$",
             "Y_i: conteo/intersección en celda i (N=775); g(·): identidad, logit o ln; A_i: área útil en W (km²); α: sobredispersión.",
             "Zeileis et al. (2008); Ver Hoef (2007)"),
            ("4. Modelos Cero-Inflados ZIP / ZINB (Excedencias P90)",
             r"$P(Y_i = 0) = \pi_i + (1 - \pi_i)\,p_{\mathrm{cnt}}(0 \mid \mu_i, \alpha), \qquad P(Y_i = y) = (1 - \pi_i)\,p_{\mathrm{cnt}}(y \mid \mu_i, \alpha)\ (y > 0)$",
             "π_i = logit⁻¹(Z_i γ): probabilidad de cero estructural; p_cnt: masa Poisson o NB2; evaluado frente a NB2 vía Vuong z.",
             "Lambert (1992); Vuong (1989)"),
        ],
        "Fuente: Formulación verificada contra dashboard/scripts/compute_parametric_bundle.py, compute_glm_bundle.py y compute_areal_glm_bundle.py.",
    ))

    generated.append(_render_plate(
        "eq_plate_02_areal_spatial",
        "Ecuaciones Fundamentales · Soporte II (Datos Areales, GWR/MGWR y Dependencia SAR/CAR)",
        [
            ("1. Cobertura Equivalente CCS y Ciclo Normalizado p",
             r"$C_u = \sum_{k=1}^{n} \frac{\mathrm{Area}(M_k \cap u)}{A_u}, \qquad p_{j,i} = \frac{t_{j,i} - t_{j,1}}{t_{j,n} - t_{j,1}} \in [0, 1]$",
             "M_k: envolvente convexa (Tb ≤ 225 K); A_u: área útil de celda o GADM u; p_{j,i}: fase inicial (<1/3), madura (1/3–2/3), final (≥2/3).",
             "Gotway & Young (2002); Segura (2026)"),
            ("2. Índice Global I de Moran y Local LISA (con ajuste FDR)",
             r"$I = \frac{N}{S_0}\frac{\sum_i \sum_j w_{ij}(y_i - \bar{y})(y_j - \bar{y})}{\sum_i (y_i - \bar{y})^2}, \qquad I_i = z_i \sum_{j=1}^{N} w_{ij}\, z_j \quad (\mathrm{con\ } \sum_j w_{ij}=1)$",
             "N=775 celdas o 24 GADM; w_{ij}: matriz de pesos (Queen, Rook, kNN, banda, kernel); z_i: anomalía estandarizada.",
             "Anselin (1995); Benjamini & Hochberg (1995)"),
            ("3. Heterogeneidad Espacial Local (GWR y Multiescala MGWR)",
             r"$y_i = \beta_0(u_i, v_i) + \sum_{k=1}^{p} \beta_k(u_i, v_i)\, x_{ik} + \varepsilon_i\ (\mathrm{GWR}), \qquad y_i = \sum_{k=0}^{p} f_{ik}(u_i, v_i; b_k) + \varepsilon_i\ (\mathrm{MGWR})$",
             "(u_i, v_i): centroide EPSG:9377; kernel bisquare adaptativo por AICc; b_k: ancho de banda óptimo propio de cada covariable en MGWR.",
             "Fotheringham et al. (2017); Oshan (2019)"),
            ("4. Jerarquía Anidada GNS/SDM y Precisión Condicional CAR/Leroux/BYM",
             r"$y = \rho W y + X\beta + W X\theta + u\ (u = \lambda W u + \varepsilon); \qquad Q_{\mathrm{Leroux}} = \tau\left[\lambda(D - W) + (1 - \lambda)I\right]$",
             "ρ: rezago endógeno; θ: rezago contextual (derrame W Xθ); impacto total = (I − ρW)⁻¹(Iβ_r + Wθ_r); Q dispersa (20.8% ≠ 0).",
             "LeSage & Pace (2014); Riebler et al. (2016)"),
        ],
        "Fuente: Formulación verificada contra dashboard/scripts/compute_areal_exploratory.py, compute_areal_heterogeneity.py y compute_areal_dependence.py.",
    ))

    generated.append(_render_plate(
        "eq_plate_03_geostats_gp",
        "Ecuaciones Fundamentales · Soporte III (Variografía, Kriging BLUP y Procesos Gaussianos)",
        [
            ("1. Retención Física A2.2 (id_xmax) y Semivariograma Matheron / Cressie–Hawkins",
             r"$\overline{P}^{\max}_{p,\phi} = \frac{1}{N_p}\sum_{y\in Y_p} \overline{P}^{\max}_{p,y,\phi}; \qquad \hat{\gamma}_M(h) = \frac{1}{2|N(h)|}\sum_{(i,j)\in N(h)} [Z(s_i)-Z(s_j)]^2$",
             "Z(s_i): intensidad climatológica en píxel IMERG físico; C_0: pepita; C_1: meseta parcial; a: rango práctico (WLS).",
             "Matheron (1963); Cressie (1993); Segura (2026)"),
            ("2. Sistema BLUP de Kriging Ordinario (KO) y Calibración MSDR",
             r"$\hat{Z}_{\mathrm{KO}}(s_0) = \sum_{i=1}^{k} \lambda_i Z(s_i)\ (\sum\lambda_i=1), \quad \sigma^2_{\mathrm{KO}}(s_0) = C(0) - \lambda^\top c_0 - \nu; \quad \mathrm{MSDR} = \frac{1}{n}\sum_{i=1}^n \frac{(Z_i - \hat{Z}_{-i})^2}{\sigma_{K,-i}^2}$",
             "c_0: covarianzas entre s_0 y k vecinos; ν: multiplicador de Lagrange; modelo calibrado requiere MSDR ≈ 1.0.",
             "Goovaerts (1997); Aristizábal (Cap. 14)"),
            ("3. Predicción Posterior GP y Log-Verosimilitud Marginal (Navaja de Occam)",
             r"$\mu_* = K_* K_y^{-1} y, \quad \Sigma_* = K_{**} - K_* K_y^{-1} K_*^\top; \qquad \ln p(y\mid X,\theta) = -\frac{1}{2}y^\top K_y^{-1} y - \frac{1}{2}\ln|K_y| - \frac{n}{2}\ln(2\pi)$",
             "K_y = K(X,X) + σ_n² I = L Lᵀ; -½ ln|K_y| penaliza complejidad automáticamente; ARD asigna ℓ_d por dimensión.",
             "Rasmussen & Williams (2006); Aristizábal (Cap. 15)"),
            ("4. Diccionario de Equivalencia Exacta GP ↔ Kriging y Extensiones Laplace",
             r"$\ell_{\mathrm{Mat\acute{e}rn-}0.5} = \frac{a_{\mathrm{Exp}}}{3}, \quad \ell_{\mathrm{RBF}} = \frac{a_{\mathrm{Gauss}}}{\sqrt{6}}, \quad \sigma_f^2 = C_1, \quad \sigma_n^2 = C_0; \qquad Y_j\mid Z_j \sim \mathrm{Poisson}(\lambda_{\mathrm{PPM},j} e^{Z_j})$",
             "Identidad exacta verificada (Δ ≤ 1.56×10⁻⁷ mm/h); GPC: P(P_max ≥ P75) vía q(f|y); LGCP: campo latente Z sobre 775 celdas.",
             "Rasmussen (2006); Møller et al. (1998)"),
        ],
        "Fuente: Formulación verificada contra dashboard/scripts/compute_surface_kriging.py y compute_surface_gp.py.",
    ))

    generated.append(_render_plate(
        "eq_plate_04_master_compendium",
        "Compendio Matemático Unificado por Soportes Espaciales (Visión Sinóptica)",
        [
            ("Soporte I · Densidad e Interacción Puntual",
             r"$\ln \lambda(s) = \beta_0 + \sum_{m=1}^{p}\beta_m z_m(s) \qquad \mathrm{vs.} \qquad L(d) - d = \sqrt{K(d)/\pi} - d$",
             "Tendencia ambiental de 1er orden (PPM) separada de atracción/agrupamiento de 2do orden (K, L, G, F).",
             "Baddeley et al. (2014)"),
            ("Soporte I vs. II · Regresión de Conteos y Cambio de Soporte",
             r"$\ln \mathbb{E}[Y_i] = \eta_i + \ln(A_i), \qquad \phi_{\mathrm{NB2}} = 1 + \alpha\mu_i \quad \mathrm{frente\ a} \quad \phi_{\mathrm{Pois}} \in [5.97,\,680.08]$",
             "La transición de centroide puntual a envolvente CCS multiplica la sobredispersión ~10× e invalida errores Poisson.",
             "Gotway (2002); Zeileis (2008)"),
            ("Soporte II · No Estacionariedad y Derrames Areales",
             r"$y_i = \sum_k \beta_k(u_i,v_i) x_{ik} + \varepsilon_i \quad (\mathrm{GWR/MGWR}) \qquad \mathrm{vs.} \qquad y = \rho W y + X\beta + W X\theta + \varepsilon \quad (\mathrm{SDM})$",
             "Disyuntiva empírica: coeficientes locales cambiantes vs. difusión espacial endógena entre celdas vecinas.",
             "Fotheringham (2017); LeSage & Pace (2014)"),
            ("Soporte III · Campo Continuo Exacto y Proceso Cox Latente",
             r"$\hat{Z}_{\mathrm{KO}}(s_0) \equiv \mu_*(s_0)\ (\Delta \leq 1.56\times 10^{-7}) \qquad \mathrm{y} \qquad \lambda_{\mathrm{LGCP}}(s) = \lambda_{\mathrm{PPM}}(s)\exp(Z(s))$",
             "Unifica geoestadística clásica y aprendizaje bayesiano continuo, absorbiendo heterogeneidad espacial no observada.",
             "Rasmussen (2006); Møller (1998)"),
        ],
        "Fuente: Compendio sinóptico de los 28 capítulos del dashboard (:3200) y los 4 capítulos del Jupyter Book.",
    ))

    return generated
