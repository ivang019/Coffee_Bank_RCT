"""Paso 3 del diseño: asignación aleatoria estratificada.

Entrada: outputs/01_elegibles.csv (exportado por sql/01_elegibilidad_estratos.sql).
Salida principal: outputs/asignacion_id_grupo.csv (id_tarjeta, grupo), que se
carga de vuelta en PostgreSQL (sql/04_balance.sql) y se entrega al simulador.

Qué hace:
  Dentro de cada uno de los 9 estratos, sortea mitad "oferta" y mitad "control"
  (aleatorización completa por estrato). Si un estrato tiene un número impar de
  tarjetas, la tarjeta sobrante se asigna también al azar.

Reproducibilidad:
  - Semilla fija (SEMILLA). Cualquiera que corra este script con la misma base
    obtiene exactamente la misma asignación.
  - Las tarjetas se ordenan por id_tarjeta antes de sortear, para que el
    resultado no dependa del orden de las filas en el archivo.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"

SEMILLA = 20261124
P_OFERTA = 0.5

# Tabla de elegibles con su estrato, exportada desde SQL
# (sql/01_elegibilidad_estratos.sql).
elegibles = pd.read_csv(SALIDA / "01_elegibles.csv")
elegibles = elegibles.sort_values(["estrato", "id_tarjeta"]).reset_index(drop=True)

rng = np.random.default_rng(SEMILLA)
grupo = pd.Series(index=elegibles.index, dtype="object")

for estrato, filas in elegibles.groupby("estrato", sort=True).groups.items():
    n = len(filas)
    n_oferta = int(np.floor(n * P_OFERTA))
    if n % 2 == 1 and rng.random() < 0.5:   # la tarjeta sobrante, al azar
        n_oferta += 1
    orden = rng.permutation(n)               # barajar las tarjetas del estrato
    etiquetas = np.where(orden < n_oferta, "oferta", "control")
    grupo.loc[filas] = etiquetas

elegibles["grupo"] = grupo

resumen = (
    elegibles.groupby(["estrato", "grupo"]).size().unstack("grupo")
    .assign(total=lambda d: d.sum(axis=1),
            pct_oferta=lambda d: (d["oferta"] / d["total"] * 100).round(2))
)

# Archivo para el simulador: solo id y grupo.
(elegibles[["id_tarjeta", "grupo"]]
 .sort_values("id_tarjeta")
 .to_csv(SALIDA / "asignacion_id_grupo.csv", index=False))
# Archivo de trabajo con todo (para la revisión de balance y el análisis).
elegibles.to_csv(SALIDA / "03_elegibles_asignados.csv.gz", index=False)
resumen.to_csv(SALIDA / "03_resumen_asignacion.csv")

print(f"Semilla: {SEMILLA}\n")
print(resumen)
print("\nTotal:", elegibles["grupo"].value_counts().to_dict())
