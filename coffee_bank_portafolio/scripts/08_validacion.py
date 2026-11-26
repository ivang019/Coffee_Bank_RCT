"""Paso 8: validación contra la verdad del simulador.

Se ejecuta SOLO en la etapa de validación, declarada por el usuario el
25-11-2026, después de congelar el plan y estimar con la tabla observada.

Uso:  python scripts/08_validacion.py <ruta a tarjetas_verdad.csv.gz>

La tabla de verdad (en la carpeta del simulador, fuera de este repositorio)
trae, para cada tarjeta,
sus DOS resultados potenciales: con oferta, Y(1), y sin oferta, Y(0). Con
ellos se calcula el efecto verdadero en nuestra muestra:

    τ_verdadero = (1/N) Σ_i [ Y_i(1) − Y_i(0) ]        (efecto de muestra finita)

y se compara con lo estimado en scripts/06_analisis.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"
if len(sys.argv) != 2:
    sys.exit("Uso: python scripts/08_validacion.py <ruta a tarjetas_verdad.csv.gz>")
VERDAD = Path(sys.argv[1])
ORDEN = [f"{a}|{p}" for a in ["6-11", "12-23", "24+"] for p in ["totalero", "revolvente", "minimo"]]

pd.set_option("display.width", 170)
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

cols = ["id_tarjeta", "acepta_si_oferta",
        "valor_neto_12m_si_oferta", "valor_neto_12m_si_control",
        "saldo_12m_si_oferta", "saldo_12m_si_control",
        "incumple_12m_si_oferta", "incumple_12m_si_control",
        "exposicion_si_oferta", "exposicion_si_control",
        "limite_12m_si_oferta", "limite_12m_si_control"]
verdad = pd.read_csv(VERDAD, usecols=cols)

asig = pd.read_csv(SALIDA / "03_elegibles_asignados.csv.gz", usecols=["id_tarjeta", "estrato", "grupo"])
obs = pd.read_csv(RAIZ / "data" / "tarjetas_resultados_12m.csv.gz")
df = (asig.merge(verdad, on="id_tarjeta", validate="one_to_one")
          .merge(obs, on=["id_tarjeta", "grupo"], validate="one_to_one"))
for lado in ["oferta", "control"]:
    df[f"exposicion_si_{lado}"] = df[f"exposicion_si_{lado}"].fillna(0.0)

# ---------------------------------------------------------------------------
# 0. ¿El simulador usó nuestra asignación? El resultado observado debe ser
#    el resultado potencial del grupo asignado.
# ---------------------------------------------------------------------------
esperado = np.where(df["grupo"] == "oferta", df["valor_neto_12m_si_oferta"], df["valor_neto_12m_si_control"])
coinciden = np.isclose(df["valor_neto_12m"], esperado).mean()

# ---------------------------------------------------------------------------
# 1. Efecto verdadero vs estimado: promedio y por estrato
# ---------------------------------------------------------------------------
df["tau_i"] = df["valor_neto_12m_si_oferta"] - df["valor_neto_12m_si_control"]

pri = pd.read_csv(SALIDA / "06_efecto_principal.csv").iloc[0]
est = pd.read_csv(SALIDA / "06_efecto_por_estrato.csv").set_index("estrato")

filas = [{"grupo": "Todas las elegibles", "verdadero": df["tau_i"].mean(),
          "estimado": pri.efecto, "ic_inf": pri.ic95_inf, "ic_sup": pri.ic95_sup,
          "decision_estimada": "—"}]
for s in ORDEN:
    sub = df[df["estrato"] == s]
    e = est.loc[s]
    filas.append({"grupo": s, "verdadero": sub["tau_i"].mean(), "estimado": e.tau_s,
                  "ic_inf": e.tau_s - 1.96 * e.ee, "ic_sup": e.tau_s + 1.96 * e.ee,
                  "decision_estimada": e.decision})
comp = pd.DataFrame(filas)
comp["error"] = comp["estimado"] - comp["verdadero"]
comp["ic95_cubre"] = (comp["ic_inf"] <= comp["verdadero"]) & (comp["verdadero"] <= comp["ic_sup"])
comp["signo_correcto"] = np.sign(comp["estimado"]) == np.sign(comp["verdadero"])
comp["decision_verdadera"] = np.where(comp["verdadero"] > 0, "OFRECER", "NO OFRECER")
comp.loc[0, "decision_verdadera"] = "—"

# ---------------------------------------------------------------------------
# 2. Calidad de la decisión: valor verdadero de cada política
# ---------------------------------------------------------------------------
v_s = df.groupby("estrato")["tau_i"].sum()
politicas = pd.DataFrame({
    "politica": ["Nadie (la elegida por la regla)", "Todos",
                 "Óptima con la verdad (ofrecer solo donde τ_s > 0)"],
    "valor_verdadero_mxn": [0.0, v_s.sum(), v_s[v_s > 0].sum()],
    "estratos_con_oferta": ["ninguno", "los 9", ", ".join(v_s[v_s > 0].index) or "ninguno"],
})

# ---------------------------------------------------------------------------
# 3. Mecanismo y LATE
# ---------------------------------------------------------------------------
mec_est = pd.read_csv(SALIDA / "06_mecanismo.csv").set_index("modelo")
mec = []
for y, base in [("saldo_12m", "saldo_12m"), ("incumple_12m", "incumple_12m"),
                ("exposicion_asignada", "exposicion"), ("limite_12m", "limite_12m")]:
    verdadero = (df[f"{base}_si_oferta"] - df[f"{base}_si_control"]).mean()
    e = mec_est.loc[y]
    mec.append({"resultado": y, "verdadero": verdadero, "estimado": e.efecto,
                "ic_inf": e.ic95_inf, "ic_sup": e.ic95_sup,
                "ic95_cubre": e.ic95_inf <= verdadero <= e.ic95_sup})
mec = pd.DataFrame(mec)

late_est = pd.read_csv(SALIDA / "06_late.csv").iloc[0]
aceptantes = df["acepta_si_oferta"] == 1
late_verdadero = df.loc[aceptantes, "tau_i"].mean()
efecto_no_aceptantes = df.loc[~aceptantes, "tau_i"].abs().max()
late = pd.DataFrame([{"verdadero": late_verdadero, "estimado": late_est.late_2sls,
                      "ic_inf": late_est.ic95_inf, "ic_sup": late_est.ic95_sup,
                      "ic95_cubre": late_est.ic95_inf <= late_verdadero <= late_est.ic95_sup,
                      "tasa_aceptacion_verdadera": aceptantes.mean(),
                      "max_efecto_en_no_aceptantes": efecto_no_aceptantes}])

comp.to_csv(SALIDA / "08_validacion_efectos.csv", index=False)
politicas.to_csv(SALIDA / "08_validacion_politicas.csv", index=False)
mec.to_csv(SALIDA / "08_validacion_mecanismo.csv", index=False)
late.to_csv(SALIDA / "08_validacion_late.csv", index=False)

print(f"Resultado observado = resultado potencial del grupo asignado: {coinciden:.2%}\n")
print("== Efecto verdadero vs estimado (valor neto, MXN por tarjeta) ==")
print(comp.to_string(index=False), "\n")
print(f"Cobertura de IC 95% en los 9 estratos: {comp['ic95_cubre'].iloc[1:].sum()}/9; "
      f"signo correcto: {comp['signo_correcto'].iloc[1:].sum()}/9\n")
print("== Valor verdadero de cada política ==\n", politicas.to_string(index=False), "\n")
print("== Mecanismo ==\n", mec.to_string(index=False), "\n")
print("== LATE ==\n", late.to_string(index=False))
