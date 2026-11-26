"""Paso 6: análisis del experimento, según el plan preregistrado congelado.

Plan: docs/plan_preregistrado.md (SHA-256 en el README, sección 8). Cada bloque de
este script indica la sección del plan que ejecuta. Nada de lo que hay aquí
se agregó después de ver los resultados; lo no previsto se marca EXPLORATORIO.

Notación (sección 4 del plan):
    Z = 1 si la tarjeta fue asignada a oferta
    D = 1 si aceptó el aumento (0 en control)
    Y = resultado; principal: valor_neto_12m
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multitest import multipletests

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"

ALFA = 0.05
SEMILLA_PERMUTACIONES = 20261125
B_PERMUTACIONES = 2000
ORDEN_ESTRATOS = [f"{a}|{p}" for a in ["6-11", "12-23", "24+"]
                  for p in ["totalero", "revolvente", "minimo"]]
COVARIABLES = ["score_buro", "ingreso_mensual", "limite",
               "saldo_previo", "uso_previo", "carga_previa"]

pd.set_option("display.width", 160)
pd.set_option("display.float_format", lambda x: f"{x:,.4f}")

# ---------------------------------------------------------------------------
# Datos: mes 0 + asignación (paso 3) unidos con los resultados a 12 meses
# ---------------------------------------------------------------------------
mes0 = pd.read_csv(SALIDA / "03_elegibles_asignados.csv.gz")
res = pd.read_csv(RAIZ / "data" / "tarjetas_resultados_12m.csv.gz")
df = mes0.merge(res, on="id_tarjeta", suffixes=("", "_res"), validate="one_to_one")
assert (df["grupo"] == df["grupo_res"]).all(), "El grupo no coincide con la asignación"

df["Z"] = (df["grupo"] == "oferta").astype(int)
df["D"] = df["acepta_oferta"].fillna(0).astype(int)
# Exposición por tarjeta asignada (sección 3): saldo al incumplir, 0 si no incumplió.
df["exposicion_asignada"] = df["exposicion"].fillna(0.0)
df["estrato"] = pd.Categorical(df["estrato"], categories=ORDEN_ESTRATOS)
N = len(df)


def ols_hc2(formula, datos):
    return smf.ols(formula, data=datos).fit(cov_type="HC2")


def fila_efecto(nombre, ajuste, coef="Z"):
    ic = ajuste.conf_int(alpha=ALFA).loc[coef]
    return {"modelo": nombre, "efecto": ajuste.params[coef], "ee": ajuste.bse[coef],
            "ic95_inf": ic[0], "ic95_sup": ic[1], "p_valor": ajuste.pvalues[coef]}


# ---------------------------------------------------------------------------
# Sección 5.1: efecto promedio (ITT) con efectos fijos de estrato, EE HC2
#   Y_i = τ Z_i + Σ_s α_s S_is + ε_i
# ---------------------------------------------------------------------------
principal = ols_hc2("valor_neto_12m ~ Z + C(estrato)", df)
efecto_principal = pd.DataFrame([fila_efecto("ITT valor neto (5.1)", principal)])

medias = (df.groupby("grupo")["valor_neto_12m"].agg(["count", "mean", "std"])
          .loc[["oferta", "control"]])

# ---------------------------------------------------------------------------
# Sección 5.2: efecto por estrato  τ̂_s = Ȳ_s,oferta − Ȳ_s,control
#   Modelo totalmente interactuado (equivale a 9 diferencias de medias) y
#   prueba conjunta de Wald H0: τ_1 = ... = τ_9.
# ---------------------------------------------------------------------------
inter = ols_hc2("valor_neto_12m ~ 0 + C(estrato) + C(estrato):Z", df)
nombres_tau = [f"C(estrato)[{s}]:Z" for s in ORDEN_ESTRATOS]

filas = []
for s, nom in zip(ORDEN_ESTRATOS, nombres_tau):
    sub = df[df["estrato"] == s]
    n_s = len(sub)
    t = inter.params[nom] / inter.bse[nom]
    filas.append({
        "estrato": s, "n": n_s, "peso": n_s / N,
        "media_oferta": sub.loc[sub.Z == 1, "valor_neto_12m"].mean(),
        "media_control": sub.loc[sub.Z == 0, "valor_neto_12m"].mean(),
        "tau_s": inter.params[nom], "ee": inter.bse[nom],
        "p_bilateral": inter.pvalues[nom],
        # Sección 6: H0: τ_s ≤ 0 (una cola, a favor de efecto positivo)
        "p_unilateral_pos": 1 - stats.norm.cdf(t),
        # Para identificar estratos donde la oferta destruye valor: H0: τ_s ≥ 0
        "p_unilateral_neg": stats.norm.cdf(t),
    })
por_estrato = pd.DataFrame(filas)

# Comprobación: τ̂ (5.1) = Σ (n_s/N) τ̂_s cuando p = ½ en todos los estratos.
tau_ponderado = (por_estrato["peso"] * por_estrato["tau_s"]).sum()

# Prueba de heterogeneidad: 8 restricciones τ_s − τ_1 = 0
R = np.zeros((8, len(inter.params)))
idx = [list(inter.params.index).index(n) for n in nombres_tau]
for k in range(1, 9):
    R[k - 1, idx[0]], R[k - 1, idx[k]] = -1, 1
wald = inter.wald_test(R, scalar=True)

# ---------------------------------------------------------------------------
# Sección 5.3 y 6: corrección de Holm y regla de decisión
# ---------------------------------------------------------------------------
rech_pos, p_holm_pos, _, _ = multipletests(por_estrato["p_unilateral_pos"], alpha=ALFA, method="holm")
rech_neg, p_holm_neg, _, _ = multipletests(por_estrato["p_unilateral_neg"], alpha=ALFA, method="holm")
_, p_holm_bi, _, _ = multipletests(por_estrato["p_bilateral"], alpha=ALFA, method="holm")
por_estrato["p_holm_pos"] = p_holm_pos
por_estrato["p_holm_neg"] = p_holm_neg
por_estrato["p_holm_bilateral"] = p_holm_bi
por_estrato["decision"] = np.select(
    [rech_pos, rech_neg],
    ["OFRECER", "NO OFRECER: destruye valor"],
    default="NO OFRECER: evidencia insuficiente",
)

# Valor de cada política:  V̂(π) = Σ_s n_s τ̂_s 1[π ofrece a s]
def valor_politica(mascara):
    m = np.asarray(mascara)
    v = (por_estrato["n"] * por_estrato["tau_s"] * m).sum()
    ee = np.sqrt(((por_estrato["n"] * por_estrato["ee"]) ** 2 * m).sum())
    return v, ee, int((por_estrato["n"] * m).sum())

politicas = []
for nombre, mascara in [("Nadie", np.zeros(9, bool)),
                        ("Todos", np.ones(9, bool)),
                        ("Focalizada (regla del plan)", rech_pos)]:
    v, ee, n_of = valor_politica(mascara)
    politicas.append({"politica": nombre, "tarjetas_con_oferta": n_of,
                      "valor_total_mxn": v, "ee_valor_total": ee,
                      "valor_por_tarjeta_elegible": v / N})
politicas = pd.DataFrame(politicas)

# ---------------------------------------------------------------------------
# Sección 7.1: mecanismo (mismo modelo que 5.1), sin corrección múltiple
# ---------------------------------------------------------------------------
mecanismo = []
for y in ["saldo_12m", "incumple_12m", "exposicion_asignada", "limite_12m"]:
    a = ols_hc2(f"{y} ~ Z + C(estrato)", df)
    fila = fila_efecto(y, a)
    fila["media_control"] = df.loc[df.Z == 0, y].mean()
    mecanismo.append(fila)
mecanismo = pd.DataFrame(mecanismo)

# ---------------------------------------------------------------------------
# Sección 7.2: LATE por mínimos cuadrados en dos etapas (2SLS), con efectos
# fijos de estrato y EE robustos (HC1). Instrumento: Z. Variable tratada: D.
# ---------------------------------------------------------------------------
S = pd.get_dummies(df["estrato"], dtype=float).to_numpy()
X = np.column_stack([df["D"].to_numpy(float), S])          # regresores
W = np.column_stack([df["Z"].to_numpy(float), S])          # instrumentos
y = df["valor_neto_12m"].to_numpy(float)
Xhat = W @ np.linalg.lstsq(W, X, rcond=None)[0]             # primera etapa
beta = np.linalg.lstsq(Xhat, y, rcond=None)[0]              # segunda etapa
u = y - X @ beta                                            # residuos con D real
XtX_inv = np.linalg.inv(Xhat.T @ Xhat)
meat = (Xhat * u[:, None] ** 2).T @ Xhat
V = XtX_inv @ meat @ XtX_inv * N / (N - X.shape[1])
late, ee_late = beta[0], np.sqrt(V[0, 0])
primera_etapa = ols_hc2("D ~ Z + C(estrato)", df)
late_tabla = pd.DataFrame([{
    "primera_etapa_tasa_aceptacion": primera_etapa.params["Z"],
    "itt_valor_neto": principal.params["Z"],
    "late_2sls": late, "ee": ee_late,
    "ic95_inf": late - 1.96 * ee_late, "ic95_sup": late + 1.96 * ee_late,
    "late_wald_simple": principal.params["Z"] / primera_etapa.params["Z"],
}])

# ---------------------------------------------------------------------------
# Sección 8: sensibilidad
# ---------------------------------------------------------------------------
# (a) Ajuste por covariables del mes 0
ajustado = ols_hc2("valor_neto_12m ~ Z + C(estrato) + " + " + ".join(COVARIABLES), df)

# (b) Inferencia por aleatorización: re-sorteo dentro de estratos.
#     Estadístico: τ̂ = Σ_s (n_s/N)(Ȳ_s,1 − Ȳ_s,0), el mismo de 5.1.
rng = np.random.default_rng(SEMILLA_PERMUTACIONES)
grupos_idx = [np.flatnonzero(df["estrato"].to_numpy() == s) for s in ORDEN_ESTRATOS]
z = df["Z"].to_numpy()

def tau_estratificado(z_vec):
    total = 0.0
    for ix in grupos_idx:
        ys, zs = y[ix], z_vec[ix]
        total += len(ix) / N * (ys[zs == 1].mean() - ys[zs == 0].mean())
    return total

tau_obs = tau_estratificado(z)
tau_perm = np.empty(B_PERMUTACIONES)
for b in range(B_PERMUTACIONES):
    zb = z.copy()
    for ix in grupos_idx:
        zb[ix] = rng.permutation(z[ix])
    tau_perm[b] = tau_estratificado(zb)
p_aleatorizacion = (1 + np.sum(np.abs(tau_perm) >= abs(tau_obs))) / (B_PERMUTACIONES + 1)

# (c) Valores extremos: recorte en percentiles 1 y 99
p1, p99 = np.percentile(df["valor_neto_12m"], [1, 99])
df["valor_neto_recortado"] = df["valor_neto_12m"].clip(p1, p99)
recortado = ols_hc2("valor_neto_recortado ~ Z + C(estrato)", df)

sensibilidad = pd.DataFrame([
    fila_efecto("Principal (5.1)", principal),
    fila_efecto("(a) Con covariables del mes 0", ajustado),
    fila_efecto("(c) Valor neto recortado p1–p99", recortado),
])
sensibilidad.loc[len(sensibilidad)] = {
    "modelo": f"(b) Aleatorización, B = {B_PERMUTACIONES}", "efecto": tau_obs,
    "ee": tau_perm.std(ddof=1), "ic95_inf": np.nan, "ic95_sup": np.nan,
    "p_valor": p_aleatorizacion}

# ---------------------------------------------------------------------------
# Guardar y mostrar
# ---------------------------------------------------------------------------
efecto_principal.to_csv(SALIDA / "06_efecto_principal.csv", index=False)
por_estrato.to_csv(SALIDA / "06_efecto_por_estrato.csv", index=False)
politicas.to_csv(SALIDA / "06_valor_politicas.csv", index=False)
mecanismo.to_csv(SALIDA / "06_mecanismo.csv", index=False)
late_tabla.to_csv(SALIDA / "06_late.csv", index=False)
sensibilidad.to_csv(SALIDA / "06_sensibilidad.csv", index=False)
pd.Series(tau_perm, name="tau_permutado").to_csv(SALIDA / "06_permutaciones.csv", index=False)

print("== Medias de valor neto por grupo ==\n", medias, "\n")
print("== 5.1 Efecto promedio (ITT) ==\n", efecto_principal.to_string(index=False))
print(f"   Comprobación Σ (n_s/N) τ̂_s = {tau_ponderado:,.4f}\n")
print("== 5.2–6 Efecto por estrato y decisión ==")
print(por_estrato[["estrato", "n", "media_oferta", "media_control", "tau_s", "ee",
                   "p_holm_pos", "p_holm_neg", "decision"]].to_string(index=False))
print(f"\n   Heterogeneidad (Wald, 8 g.l.): estadístico = {float(wald.statistic):,.2f}, "
      f"p = {float(wald.pvalue):.4g}\n")
print("== 6 Valor de cada política ==\n", politicas.to_string(index=False), "\n")
print("== 7.1 Mecanismo ==\n", mecanismo.to_string(index=False), "\n")
print("== 7.2 LATE ==\n", late_tabla.to_string(index=False), "\n")
print("== 8 Sensibilidad ==\n", sensibilidad.to_string(index=False))
