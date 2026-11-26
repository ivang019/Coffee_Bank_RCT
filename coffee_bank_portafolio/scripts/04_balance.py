"""Paso 4 del diseño: revisión de balance.

Pregunta: ¿la moneda dejó dos grupos parecidos en todo lo que sabíamos antes
del experimento (mes 0)?

Medidas:
  - Diferencia estandarizada de medias (SMD):
        SMD = (media_oferta − media_control) / sqrt((var_oferta + var_control) / 2)
    No depende del tamaño de muestra. Regla práctica: |SMD| < 0.1 = buen balance
    (Austin, 2009, Statistics in Medicine 28:3083–3107).
  - Prueba t de diferencia de medias (p-valor). Con ~50 variables, por puro azar
    se esperan ~2–3 con p < 0.05; eso NO indica un problema.
  - Las variables categóricas se convierten en indicadores (una por categoría).
  - Las variables de estratificación (antigüedad, tipo_pago) están balanceadas
    por construcción; se incluyen como verificación.
"""
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"

datos = pd.read_csv(SALIDA / "03_elegibles_asignados.csv.gz")

NO_COVARIABLES = {"id_tarjeta", "llave_enif", "grupo", "estrato",
                  "aumento_reciente", "atraso_6m"}  # las dos últimas valen 0 en todos
categoricas = [c for c in datos.columns
               if not pd.api.types.is_numeric_dtype(datos[c])
               and c not in NO_COVARIABLES]
numericas = [c for c in datos.columns
             if c not in NO_COVARIABLES and c not in categoricas]

X = pd.concat(
    [datos[numericas].astype(float),
     pd.get_dummies(datos[categoricas], prefix_sep="=").astype(float)],
    axis=1,
)
es_oferta = (datos["grupo"] == "oferta").to_numpy()


def balance(X, es_oferta):
    a, b = X[es_oferta], X[~es_oferta]
    m1, m0 = a.mean(), b.mean()
    v1, v0 = a.var(), b.var()
    smd = (m1 - m0) / np.sqrt((v1 + v0) / 2)
    ee = np.sqrt(v1 / len(a) + v0 / len(b))
    t = (m1 - m0) / ee
    p = t.abs().apply(lambda x: 2 * (1 - NormalDist().cdf(x)))
    return pd.DataFrame({"media_oferta": m1, "media_control": m0,
                         "smd": smd, "p_valor": p})


tabla = balance(X, es_oferta).round(4)
tabla.to_csv(SALIDA / "04_balance.csv")

# Balance dentro de cada estrato: la peor |SMD| de cada uno.
peor = []
for estrato, idx in datos.groupby("estrato").groups.items():
    sub = balance(X.loc[idx], es_oferta[idx])
    sub = sub.dropna(subset=["smd"])
    peor.append((estrato, len(idx), sub["smd"].abs().max(),
                 sub["smd"].abs().idxmax()))
peor = pd.DataFrame(peor, columns=["estrato", "n", "max_abs_smd", "variable"])
peor.to_csv(SALIDA / "04_balance_por_estrato.csv", index=False)

pd.set_option("display.width", 140)
pd.set_option("display.max_rows", 200)
print(f"Variables revisadas: {len(tabla)}")
print(f"Máximo |SMD| global: {tabla['smd'].abs().max():.4f}")
print(f"Variables con |SMD| >= 0.1: {(tabla['smd'].abs() >= 0.1).sum()}")
print(f"Variables con p < 0.05: {(tabla['p_valor'] < 0.05).sum()} "
      f"(esperadas por azar ≈ {0.05 * len(tabla):.1f})\n")
print(tabla.sort_values("smd", key=abs, ascending=False).head(10), "\n")
print("Peor |SMD| dentro de cada estrato\n", peor.round(4).to_string(index=False))
