"""Figuras del diseño para el plan preregistrado (SVG, sin dependencias extra).

El entorno no tiene matplotlib y no se instala por una sola figura: las
gráficas se escriben directamente como SVG, que GitHub y los navegadores
muestran como imagen.

Salidas en docs/figuras/:
  - estratos_tamano_mde.svg : tarjetas por estrato y efecto mínimo detectable
  - balance_smd.svg         : diferencias estandarizadas oferta vs control
"""
from html import escape
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"
FIGURAS = RAIZ / "docs" / "figuras"
FIGURAS.mkdir(parents=True, exist_ok=True)

TINTA = "#1f2933"
GRIS = "#7b8794"
REJILLA = "#e4e7eb"
AZUL = "#2563eb"
NARANJA = "#d97706"
FUENTE = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"


def texto(x, y, contenido, tam=12, color=TINTA, ancla="start", peso="normal"):
    return (f"<text x='{x:.1f}' y='{y:.1f}' font-size='{tam}' fill='{color}' "
            f"text-anchor='{ancla}' font-weight='{peso}' {FUENTE}>{escape(str(contenido))}</text>")


def lienzo(ancho, alto, cuerpo):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{ancho}' height='{alto}' "
            f"viewBox='0 0 {ancho} {alto}'>"
            f"<rect width='100%' height='100%' fill='white'/>{''.join(cuerpo)}</svg>")


# ---------------------------------------------------------------------------
# Figura 1: tamaño de cada estrato y precisión alcanzable
# ---------------------------------------------------------------------------
poder = pd.read_csv(SALIDA / "02_poder_mde.csv")
orden = [f"{a}|{p}" for a in ["6-11", "12-23", "24+"]
         for p in ["totalero", "revolvente", "minimo"]]
estr = poder.set_index("estrato").loc[orden].reset_index()

ancho, fila, arriba = 900, 34, 78
alto = arriba + fila * len(estr) + 50
x0_barra, ancho_barra = 170, 380
x0_mde, ancho_mde = 640, 220
n_max = estr["n"].max()
mde_max = 0.18

c = [texto(20, 30, "Tamaño y precisión por estrato", 17, peso="600"),
     texto(20, 52, "Tarjetas elegibles por casilla y efecto mínimo detectable "
                   "(poder 80%, α 5%, corrección Bonferroni por 9 estratos)", 12, GRIS),
     texto(x0_barra, arriba - 8, "Tarjetas elegibles", 12, GRIS, peso="600"),
     texto(x0_mde, arriba - 8, "Efecto mínimo detectable (desv. estándar)", 12, GRIS, peso="600")]

for v in [0.05, 0.10, 0.15]:
    x = x0_mde + v / mde_max * ancho_mde
    c.append(f"<line x1='{x:.1f}' y1='{arriba}' x2='{x:.1f}' "
             f"y2='{arriba + fila * len(estr)}' stroke='{REJILLA}'/>")
    c.append(texto(x, arriba + fila * len(estr) + 16, f"{v:.2f}", 11, GRIS, "middle"))

for i, r in estr.iterrows():
    y = arriba + i * fila
    if i % 3 == 0 and i > 0:
        c.append(f"<line x1='20' y1='{y:.1f}' x2='{ancho - 20}' y2='{y:.1f}' stroke='{REJILLA}'/>")
    antig, pago = r["estrato"].split("|")
    c.append(texto(20, y + 22, f"{antig} meses · {pago}", 12))
    w = r["n"] / n_max * ancho_barra
    c.append(f"<rect x='{x0_barra}' y='{y + 9:.1f}' width='{w:.1f}' height='17' "
             f"rx='2' fill='{AZUL}'/>")
    c.append(texto(x0_barra + w + 6, y + 22, f"{int(r['n']):,}", 11, TINTA))
    xm = x0_mde + r["mde_sd_bonferroni"] / mde_max * ancho_mde
    c.append(f"<line x1='{x0_mde}' y1='{y + 17.5:.1f}' x2='{xm:.1f}' y2='{y + 17.5:.1f}' "
             f"stroke='{NARANJA}' stroke-width='2'/>")
    c.append(f"<circle cx='{xm:.1f}' cy='{y + 17.5:.1f}' r='5' fill='{NARANJA}'/>")
    c.append(texto(xm + 9, y + 22, f"{r['mde_sd_bonferroni']:.3f}", 11, TINTA))

(FIGURAS / "estratos_tamano_mde.svg").write_text(lienzo(ancho, alto, c), encoding="utf-8")


# ---------------------------------------------------------------------------
# Figura 2: balance (love plot) de las 25 variables con mayor |SMD|
# ---------------------------------------------------------------------------
bal = pd.read_csv(SALIDA / "04_balance.csv", index_col=0)
bal["abs_smd"] = bal["smd"].abs()
top = bal.sort_values("abs_smd", ascending=False).head(25).reset_index()
top.columns = ["variable"] + list(top.columns[1:])

ancho, fila, arriba = 900, 22, 80
alto = arriba + fila * len(top) + 60
x0, ancho_eje = 290, 560
lim = 0.12

c = [texto(20, 30, "Balance entre oferta y control (mes 0)", 17, peso="600"),
     texto(20, 52, f"Diferencia estandarizada de medias |SMD|; las 25 mayores de "
                   f"{len(bal)} variables. Umbral convencional: 0.10", 12, GRIS)]

for v in [0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12]:
    x = x0 + v / lim * ancho_eje
    color, guion = (NARANJA, "6,4") if v == 0.10 else (REJILLA, "")
    c.append(f"<line x1='{x:.1f}' y1='{arriba - 6}' x2='{x:.1f}' "
             f"y2='{arriba + fila * len(top)}' stroke='{color}' stroke-dasharray='{guion}'/>")
    c.append(texto(x, arriba + fila * len(top) + 18, f"{v:.2f}", 11, GRIS, "middle"))
c.append(texto(x0 + 0.10 / lim * ancho_eje + 6, arriba - 10, "umbral 0.10", 11, NARANJA))

for i, r in top.iterrows():
    y = arriba + i * fila + fila / 2
    c.append(texto(x0 - 12, y + 4, r["variable"], 11, TINTA, "end"))
    x = x0 + r["abs_smd"] / lim * ancho_eje
    c.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='4.5' fill='{AZUL}'/>")

c.append(texto(x0 + ancho_eje / 2, alto - 14, "|SMD|", 12, GRIS, "middle"))
(FIGURAS / "balance_smd.svg").write_text(lienzo(ancho, alto, c), encoding="utf-8")

print("Figuras en", FIGURAS)
