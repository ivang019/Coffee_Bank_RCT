"""Paso 2 del diseño: análisis de poder (efecto mínimo detectable, MDE).

Pregunta que responde: con las tarjetas que tenemos en cada estrato, ¿qué tan
pequeño puede ser un efecto y aun así detectarlo?

Fórmula (diferencia de medias, dos grupos, asignación con proporción p):
    MDE = (z_{1-α/2} + z_{poder}) × σ × sqrt( 1 / (p (1-p) N) )

  - N: tarjetas del estrato; p = 0.5 (mitad oferta, mitad control).
  - σ: desviación estándar del resultado. Todavía no conocemos los resultados,
    así que el MDE se expresa:
      a) en unidades de σ (tamaño de efecto estandarizado), y
      b) para incumplimiento (sí/no), en puntos porcentuales, con σ = sqrt(q(1-q))
         para tasas base q SUPUESTAS (no observadas; ver nota en la salida).
  - Es conservador: no incluye la ganancia de precisión por ajustar con
    variables del mes 0.

Referencia: Duflo, Glennerster y Kremer, "Using Randomization in Development
Economics Research: A Toolkit", sec. 4 (poder estadístico).
"""
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"

ALFA = 0.05
PODER = 0.80
P_OFERTA = 0.5
N_ESTRATOS = 9
TASAS_BASE_SUPUESTAS = [0.02, 0.05, 0.10]   # supuestos, no datos

z = NormalDist().inv_cdf
factor_simple = z(1 - ALFA / 2) + z(PODER)
# Bonferroni: si se prueban los 9 estratos, cada prueba usa α/9.
factor_bonf = z(1 - ALFA / (2 * N_ESTRATOS)) + z(PODER)


def mde_sd(n, factor):
    """MDE en unidades de desviación estándar."""
    return factor * np.sqrt(1 / (P_OFERTA * (1 - P_OFERTA) * n))


# Conteos por estrato exportados desde SQL (sql/01_elegibilidad_estratos.sql).
conteo = pd.read_csv(SALIDA / "01_elegibles_por_estrato.csv")
tabla = pd.concat(
    [conteo[["estrato", "n"]],
     pd.DataFrame({"estrato": ["TODOS (efecto promedio)"], "n": [conteo["n"].sum()]})],
    ignore_index=True,
)
tabla["mde_sd"] = mde_sd(tabla["n"], factor_simple)
tabla["mde_sd_bonferroni"] = mde_sd(tabla["n"], factor_bonf)
tabla.loc[tabla["estrato"].str.startswith("TODOS"), "mde_sd_bonferroni"] = np.nan
for q in TASAS_BASE_SUPUESTAS:
    tabla[f"mde_pp_incumple_{int(q*100)}pct"] = (
        mde_sd(tabla["n"], factor_bonf) * np.sqrt(q * (1 - q)) * 100
    )
# Para el promedio general no aplica Bonferroni.
total = tabla["estrato"].str.startswith("TODOS")
for q in TASAS_BASE_SUPUESTAS:
    tabla.loc[total, f"mde_pp_incumple_{int(q*100)}pct"] = (
        mde_sd(tabla.loc[total, "n"], factor_simple) * np.sqrt(q * (1 - q)) * 100
    )

tabla.round(3).to_csv(SALIDA / "02_poder_mde.csv", index=False)

pd.set_option("display.width", 140)
print(f"α = {ALFA}, poder = {PODER}, proporción en oferta = {P_OFERTA}")
print(f"Factor z simple = {factor_simple:.2f}; con Bonferroni (9 estratos) = {factor_bonf:.2f}\n")
print(tabla.round(3).to_string(index=False))
print("\nmde_pp_*: puntos porcentuales de incumplimiento 90+ a 12 meses, por estrato con "
      "Bonferroni; tasas base supuestas, no observadas.")
