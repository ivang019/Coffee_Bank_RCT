"""Lo que la simulación le entrega al analista, en dos momentos.

1. Antes del experimento, la BASE DE DISEÑO: las 46 variables del mes 0, sin
   elegibilidad, estratos, asignación ni resultados.

       python simulacion/entregar.py mes0 <tarjetas_verdad.csv.gz> <salida.csv.gz>

2. Después de que el analista entrega su asignación (id_tarjeta, grupo), la
   TABLA OBSERVADA: a cada tarjeta asignada se le pega el resultado potencial
   de SU grupo. La aceptación solo existe en el grupo oferta.

       python simulacion/entregar.py observada <tarjetas_verdad.csv.gz> <asignacion.csv> <salida.csv.gz>

Los archivos se comprimen con fecha fija (mtime = 0), para que su huella
SHA-256 no cambie al regenerarlos.
"""
import gzip
import sys

import numpy as np
import pandas as pd

COLUMNAS_MES0 = [
    "id_tarjeta", "llave_enif", "sexo", "edad", "escolaridad", "estado_conyugal",
    "condicion_actividad", "posicion_ocupacion", "ingreso_imputado", "ingreso_bajo_piso",
    "ingreso_variable", "formal", "indigena", "region", "tam_localidad", "smartphone",
    "cuenta_nomina", "cuenta_ahorro", "cuenta_app_no_bancaria", "usa_app_banco",
    "tarjeta_departamental", "credito_nomina", "credito_personal", "credito_automotriz",
    "credito_vivienda", "credito_app", "atraso_tarjeta_desde_jun23", "usos_tarjeta_mes",
    "rechazo_credito_previo", "credito_ante_sobregasto", "ingreso_mensual",
    "nomina_en_banco", "tarjetas_otros_bancos", "productos_banco", "consultas_buro_6m",
    "pct_saldo_promociones", "tipo_tarjeta", "limite", "antiguedad", "aumento_reciente",
    "tipo_pago", "atraso_6m", "saldo_previo", "uso_previo", "carga_previa", "score_buro",
]
RESULTADOS = ["limite_12m", "saldo_12m", "incumple_12m", "exposicion", "valor_neto_12m"]


def escribir_gz(tabla, ruta):
    with open(ruta, "wb") as crudo, gzip.GzipFile(fileobj=crudo, mode="wb", mtime=0) as gz:
        gz.write(tabla.to_csv(index=False).encode("utf-8"))


def mes0(verdad, salida):
    escribir_gz(pd.read_csv(verdad, usecols=COLUMNAS_MES0)[COLUMNAS_MES0], salida)


def observada(verdad, asignacion, salida):
    v = pd.read_csv(verdad, usecols=["id_tarjeta", "acepta_si_oferta"]
                    + [f"{c}_si_{g}" for c in RESULTADOS for g in ("oferta", "control")])
    a = pd.read_csv(asignacion)
    if not set(a["grupo"]) <= {"oferta", "control"} or a["id_tarjeta"].duplicated().any():
        sys.exit("La asignación debe tener id_tarjeta único y grupo 'oferta' o 'control'.")
    d = a.merge(v, on="id_tarjeta", how="left", validate="one_to_one")
    es_oferta = d["grupo"].eq("oferta").to_numpy()
    d["acepta_oferta"] = np.where(es_oferta, d["acepta_si_oferta"], np.nan)
    for c in RESULTADOS:
        d[c] = np.where(es_oferta, d[f"{c}_si_oferta"], d[f"{c}_si_control"])
    escribir_gz(d[["id_tarjeta", "grupo", "acepta_oferta"] + RESULTADOS], salida)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "mes0":
        mes0(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 5 and sys.argv[1] == "observada":
        observada(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
