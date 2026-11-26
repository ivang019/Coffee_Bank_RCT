# ¿Conviene subir el límite de crédito?
### Experimento aleatorio de una oferta de aumento de límite en tarjetas de crédito · Coffee Bank

> **Datos sintéticos.** Coffee Bank es un banco ficticio. Su cartera se calibró con cifras públicas de Banxico de un banco grande de México y con perfiles de la ENIF 2024. Ningún dato corresponde a clientes reales.

| | |
|---|---|
| **Pregunta** | ¿Ofrecer un aumento de 25% en el límite aumenta el valor que deja cada tarjeta? ¿A quién conviene ofrecerlo? |
| **Diseño** | Experimento aleatorio estratificado: 230,759 tarjetas, 9 estratos, 50/50 |
| **Análisis** | Por intención de tratar, con un plan **preregistrado y congelado** antes de ver los resultados |
| **Herramientas** | PostgreSQL 18 (preparación y controles) · Python 3.12 con pandas y statsmodels (asignación e inferencia) |

---

## Resumen ejecutivo

> **Recomendación: no lanzar la oferta.** Ofrecer el aumento a todas las tarjetas elegibles **reduce** el valor neto a 12 meses en **\$166 por tarjeta** (IC 95%: −\$272 a −\$60; p = 0.002), unos **\$38 millones** en la cartera elegible.

- **El daño se concentra en quienes pagan el mínimo.** Pierden entre \$1,416 y \$4,049 por tarjeta, más cuanto más nuevo es el cliente, con confianza estadística aun corrigiendo por 9 comparaciones.
- **En los totaleros el efecto es prácticamente cero**: pagan el total cada mes, así que más límite no genera intereses.
- **Ningún estrato muestra un efecto positivo confirmado.** El único estimado positivo, revolventes con 24+ meses (+\$203), no alcanza confianza estadística.
- **Mecanismo probable:** la oferta sube la deuda (+\$1,058 por tarjeta) sin cambiar cuántos clientes incumplen, pero los que incumplen deben más (+\$346 de exposición). Los intereses extra no compensan.
- **El resultado es robusto** a ajustar por covariables, recortar valores extremos y a la inferencia por aleatorización.
- **Validado contra la verdad del simulador:** el efecto verdadero es −\$154; los 10 intervalos de confianza lo contienen y el signo es correcto en los 9 estratos.

![Efecto de la oferta por estrato](docs/figuras/efecto_por_estrato.svg)

---

## 1. Contexto y pregunta de negocio

Subir el límite de una tarjeta tiene dos caras:

| Lado bueno | Lado malo |
|---|---|
| El cliente usa más la tarjeta y genera más **intereses**. | El cliente se endeuda más y, si deja de pagar, la **pérdida** es mayor. |

La evidencia mexicana muestra que los tarjetahabientes **sí** se endeudan más cuando les suben el límite. En un banco grande, 100 pesos de límite extra se tradujeron en 32 pesos de deuda adicional a 12 meses, y en 69 pesos entre los clientes nuevos que pagan el mínimo ([Castellanos et al., NBER WP 24849](https://www.nber.org/system/files/working_papers/w24849/revisions/w24849.rev4.pdf), rev. nov-2024, Tabla OA-14). Pero esa estimación **no es experimental** y **no mide si el banco gana o pierde**.

Este proyecto responde esa pregunta con un experimento:

> **¿Cuál es el efecto causal de ofrecer un aumento de 25% en el límite sobre el valor neto que deja cada tarjeta en 12 meses?**

### De dónde salen los datos

Los datos de tarjetas a nivel cliente son privados, así que el experimento se corre sobre una **simulación calibrada**, con dos papeles separados como en un experimento real:

| Papel | Qué hace | Qué sabe |
|---|---|---|
| **Simulación** ([`simulacion/`](simulacion/README.md)) | Construye la cartera de 300,000 tarjetas y el comportamiento de cada una durante 12 meses **con y sin** oferta | El mecanismo y el efecto verdadero |
| **Análisis** (el resto del repositorio) | Diseña el experimento, asigna, estima y recomienda | Solo lo que vería el banco: el mes 0 y los resultados de su asignación |

La cartera se ancló en perfiles reales de la ENIF 2024, en cifras públicas de Banxico y en la evidencia de Castellanos et al. La metodología completa, los supuestos y cómo regenerar los datos están en [`simulacion/README.md`](simulacion/README.md).

---

## 2. Diseño del experimento

```mermaid
flowchart LR
    A["Cartera<br/>300,000"] --> B["Elegibles<br/>230,759"]
    A -.->|"< 6 meses · 23,896<br/>aumento reciente · 41,597<br/>atraso · 3,748"| X["Fuera"]
    B --> C["9 estratos<br/>antigüedad × pago"]
    C --> D["Sorteo 50/50<br/>por estrato"]
    D --> E["Oferta<br/>115,381"]
    D --> F["Control<br/>115,378"]
    E --> G["Resultados<br/>a 12 meses"]
    F --> G
```

| Elemento | Decisión | Justificación |
|---|---|---|
| **Elegibilidad** | Antigüedad ≥ 6 meses, sin aumento de límite ni atraso en 6 meses | Dos reglas siguen el diseño de Castellanos et al. (pp. 7 y 14); la tercera es de negocio: no superponer aumentos |
| **Estratos** | Antigüedad (6–11, 12–23, 24+) × forma de pago (totalero, revolvente, mínimo) | Las dos variables que el banco del estudio usaba para predecir incumplimiento |
| **Asignación** | 50/50 dentro de cada estrato, semilla `20261124` | Garantiza el equilibrio en las variables de mayor riesgo y precisión por estrato |
| **Tratamiento** | Una oferta que el cliente acepta o no | El banco controla la oferta, no la aceptación |
| **Resultado principal** | Valor neto a 12 meses: intereses − costo de fondeo − pérdidas | Mide la rentabilidad, no solo el crecimiento de la deuda |

**Poder.** Aun la casilla más chica (6–11 meses, mínimo; 1,943 tarjetas) detecta efectos de 0.16 desviaciones estándar con corrección por 9 estratos. Para el promedio general, 0.012.

![Tamaño y precisión por estrato](docs/figuras/estratos_tamano_mde.svg)

**Balance.** La moneda dejó grupos prácticamente idénticos: en 76 características del mes 0, la mayor diferencia estandarizada es 0.014, muy por debajo del umbral convencional de 0.10.

![Balance entre oferta y control](docs/figuras/balance_smd.svg)

---

## 3. Plan preregistrado

Antes de pedir los resultados al simulador, todo el análisis quedó fijado en [`docs/plan_preregistrado.md`](docs/plan_preregistrado.md): qué medir, cómo estimarlo, cómo corregir por comparaciones múltiples y qué regla usar para decidir. El documento se **congeló** el 25 de noviembre de 2026 con huella SHA-256 `F23DCE50…011AA421` y no se ha modificado. Se mantiene como archivo aparte para que esa huella pueda verificarse.

**Todos los resultados de este README estaban previstos en el plan. No hay análisis exploratorios.**

---

## 4. Resultados

### 4.1 Efecto promedio

Cada tarjeta tiene dos resultados posibles, con oferta $Y_i(1)$ y sin oferta $Y_i(0)$, y solo se observa uno. El efecto de la intención de tratar es:

$$
\tau_{\text{ITT}} = \mathbb{E}\left[Y_i(1) - Y_i(0)\right]
$$

Se estima con una regresión con efectos fijos de estrato y errores robustos HC2:

$$
Y_i = \tau\, Z_i + \sum_{s=1}^{9} \alpha_s S_{is} + \varepsilon_i
\quad\Longrightarrow\quad
\hat{\tau} = \sum_{s=1}^{9} \frac{n_s}{N}\left(\bar{Y}_{s,\text{oferta}} - \bar{Y}_{s,\text{control}}\right)
$$

| | Valor neto promedio |
|---|---:|
| Oferta | \$1,049 |
| Control | \$1,216 |
| **Efecto (ITT)** | **−\$166** (EE \$54; IC 95%: −\$272 a −\$60; p = 0.002) |

### 4.2 Efecto por estrato y decisión

La regla preregistrada recomienda ofrecer en el estrato $s$ solo si se rechaza $H_0: \tau_s \le 0$ con prueba unilateral y corrección de Holm al 5%.

| Estrato | Efecto | IC 95% | Decisión |
|---|---:|---|---|
| 6–11 meses · totalero | −\$28 | −\$162 a \$107 | Evidencia insuficiente |
| 6–11 meses · revolvente | −\$627 | −\$1,867 a \$614 | Evidencia insuficiente |
| 6–11 meses · mínimo | **−\$4,049** | −\$6,707 a −\$1,392 | **Destruye valor** |
| 12–23 meses · totalero | −\$23 | −\$109 a \$63 | Evidencia insuficiente |
| 12–23 meses · revolvente | −\$413 | −\$1,266 a \$439 | Evidencia insuficiente |
| 12–23 meses · mínimo | **−\$2,932** | −\$4,861 a −\$1,002 | **Destruye valor** |
| 24+ meses · totalero | −\$12 | −\$53 a \$29 | Evidencia insuficiente |
| 24+ meses · revolvente | +\$203 | −\$212 a \$619 | Evidencia insuficiente |
| 24+ meses · mínimo | **−\$1,416** | −\$2,346 a −\$487 | **Destruye valor** |

Los intervalos de esta tabla no están corregidos por comparaciones múltiples; la decisión sí usa la corrección de Holm. El efecto **difiere entre estratos** (prueba de Wald conjunta, p = 0.0003).

| Política | Tarjetas con oferta | Valor total estimado a 12 meses |
|---|---:|---:|
| Ofrecer a nadie | 0 | \$0 |
| Ofrecer a todas | 230,759 | **−\$38.4 millones** (EE \$12.5 M) |
| Focalizada (regla del plan) | 0 | \$0: ningún estrato cumple la regla |

### 4.3 ¿Por qué pierde dinero? Mecanismo

| Resultado | Efecto de la oferta | Nivel en control |
|---|---:|---:|
| Límite al mes 12 | +\$8,799 | \$74,016 |
| Saldo al mes 12 | **+\$1,058** | \$26,674 |
| Incumplimiento 90+ a 12 meses | +0.1 pp (p = 0.20) | 4.0% |
| Exposición por tarjeta asignada¹ | **+\$346** | \$2,484 |

¹ Saldo al incumplir si incumplió; 0 si no. Así se compara a todas las tarjetas sin condicionar en un resultado posterior a la asignación.

**Lectura.** La oferta sube la deuda unos **12 pesos por cada 100 de límite** (\$1,058 / \$8,799), menos que los 32 del estudio de referencia, que trataba otra población. **No cambia cuántos clientes incumplen, pero sí cuánto deben los que incumplen.** Los intereses adicionales no alcanzan a cubrir esa mayor pérdida más el costo de fondear el saldo. Es una interpretación consistente con los datos, no una descomposición: la base reporta el valor neto ya agregado.

El incumplimiento a 12 meses aquí reportado **no** equivale a mora, probabilidad de incumplimiento ni IMOR.

### 4.4 Efecto en quienes aceptan (LATE)

El 48.1% del grupo oferta aceptó el aumento. Usando la asignación como instrumento de la aceptación:

$$
\tau_{\text{LATE}} = \frac{\tau_{\text{ITT}}}{\text{tasa de aceptación}} = \frac{-166}{0.481} \approx -\$345
\qquad (\text{IC 95\%: } -\$565 \text{ a } -\$125)
$$

Supone que la oferta solo afecta el valor neto **a través** de su aceptación. Es complementario: la decisión del banco depende del ITT.

### 4.5 Robustez

| Prueba | Efecto | p |
|---|---:|---:|
| Principal | −\$166 | 0.002 |
| Ajustando por score, ingreso, límite, saldo, uso y carga del mes 0 | −\$130 | 0.008 |
| Recortando el valor neto en los percentiles 1 y 99 | −\$101 | 0.029 |
| Inferencia por aleatorización (2,000 re-sorteos dentro de estratos) | −\$166 | 0.0025 |

En ningún caso cambia el signo ni se pierde la significancia: según el criterio fijado en el plan, la conclusión es robusta.

![Inferencia por aleatorización](docs/figuras/inferencia_aleatorizacion.svg)

---

## 5. Recomendación y siguientes pasos

| Segmento | Recomendación |
|---|---|
| **Pago mínimo** (los 3 estratos) | **No ofrecer.** Destruye valor con claridad, sobre todo en clientes nuevos. |
| **Totaleros** | No ofrecer. No cambia el valor; solo agrega exposición. |
| **Revolventes** | No ofrecer por ahora. El indicio positivo en 24+ meses (+\$203) justificaría un **experimento nuevo, enfocado** en ese segmento, quizá con un aumento menor. |

---

## 6. Limitaciones

| Limitación | Consecuencia |
|---|---|
| Horizonte de 12 meses | Pérdidas posteriores no se observan; el valor neto es de corto plazo. |
| Solo tarjetas elegibles (77% de la cartera) | No aplica a tarjetas nuevas, con aumento reciente o con atraso. |
| Un solo tamaño de aumento (25%) | No dice nada sobre aumentos de otro tamaño. |
| Valor neto agregado | El mecanismo se infiere, no se descompone. |
| Datos sintéticos | Demuestra el método; los números no describen a ningún banco real. |

---

## 7. Validación contra la verdad

Los datos provienen de un simulador que guarda, para cada tarjeta, **sus dos resultados potenciales**: con oferta y sin oferta. Durante todo el análisis esa verdad permaneció sellada. Después de congelar el plan y estimar, se abrió para comparar:

$$
\tau^{\text{verdadero}} = \frac{1}{N}\sum_{i=1}^{N}\left[Y_i(1) - Y_i(0)\right]
$$

Primero se verificó que el simulador usó la asignación de este proyecto: el resultado observado coincide con el resultado potencial del grupo asignado en el 100% de las tarjetas.

| Grupo | Verdadero | Estimado | IC 95% | ¿Lo cubre? | Decisión estimada | Decisión con la verdad |
|---|---:|---:|---|:---:|---|---|
| **Todas las elegibles** | **−\$154** | **−\$166** | −\$272 a −\$60 | ✅ | — | — |
| 6–11 · totalero | −\$61 | −\$28 | −\$162 a \$107 | ✅ | No ofrecer | No ofrecer |
| 6–11 · revolvente | −\$541 | −\$627 | −\$1,867 a \$614 | ✅ | No ofrecer | No ofrecer |
| 6–11 · mínimo | −\$3,381 | −\$4,049 | −\$6,707 a −\$1,392 | ✅ | No ofrecer | No ofrecer |
| 12–23 · totalero | −\$27 | −\$23 | −\$109 a \$63 | ✅ | No ofrecer | No ofrecer |
| 12–23 · revolvente | −\$123 | −\$413 | −\$1,266 a \$439 | ✅ | No ofrecer | No ofrecer |
| 12–23 · mínimo | −\$2,135 | −\$2,932 | −\$4,861 a −\$1,002 | ✅ | No ofrecer | No ofrecer |
| 24+ · totalero | −\$20 | −\$12 | −\$53 a \$29 | ✅ | No ofrecer | No ofrecer |
| 24+ · revolvente | **+\$81** | +\$203 | −\$212 a \$619 | ✅ | No ofrecer | **Ofrecer** |
| 24+ · mínimo | −\$1,258 | −\$1,416 | −\$2,346 a −\$487 | ✅ | No ofrecer | No ofrecer |

| Comprobación | Resultado |
|---|---|
| Intervalos de 95% que contienen el efecto verdadero | **10 de 10** (promedio y 9 estratos) |
| Signo correcto del efecto | **9 de 9** estratos |
| Mecanismo: saldo, incumplimiento, exposición y límite | Los 4 intervalos contienen el valor verdadero (saldo: verdadero +\$1,132 vs estimado +\$1,058; incumplimiento: +0.04 pp vs +0.10 pp) |
| LATE | Verdadero −\$320 vs estimado −\$345; el intervalo lo contiene |

**Calidad de la decisión.** La regla eligió no ofrecer a nadie, con valor verdadero de \$0. Ofrecer a todas habría costado **\$35.6 millones**. La política óptima, conociendo la verdad, habría ofrecido solo a los revolventes con 24+ meses, con una ganancia de **\$3.0 millones**. Ese es el único error de la regla: dejó pasar un efecto positivo pequeño (+\$81 por tarjeta) que el experimento no tenía precisión suficiente para confirmar. Es el costo esperado de una regla conservadora, y es justo el segmento que la sección 5 recomienda probar con un experimento enfocado.

---

## 8. Reproducibilidad

```mermaid
flowchart LR
    G["simulacion/generar<br/>cartera y verdad"] -.->|"entregar mes0"| S0["sql/00<br/>carga mes 0"]
    S0 --> S1["sql/01<br/>elegibilidad y estratos"]
    S1 --> P2["scripts/02<br/>poder"]
    S1 --> P3["scripts/03<br/>asignación"]
    P3 --> S4["sql/04<br/>controles"]
    P3 --> P4["scripts/04<br/>balance"]
    P3 -.->|"entregar observada"| S5["sql/05<br/>controles de llegada"]
    S5 --> P6["scripts/06<br/>análisis"]
    P6 --> P7["scripts/07<br/>figuras"]
    P6 --> P8["scripts/08<br/>validación"]
    G -.->|"verdad"| P8
```

Las líneas punteadas son las entregas entre simulación y análisis.

| Paso | Archivo | Qué hace |
|---|---|---|
| S | `simulacion/generar_base_tarjetas.py` · `simulacion/entregar.py` | Genera la cartera y los resultados potenciales; entrega la base del mes 0 y, tras la asignación, la tabla observada. Instrucciones en [`simulacion/README.md`](simulacion/README.md) |
| 0 | `sql/00_carga_mes0.sql` | Carga la base del mes 0 generando el `CREATE TABLE` desde el encabezado del CSV |
| 1 | `sql/01_elegibilidad_estratos.sql` | Cascada de elegibilidad, tabla `elegibles`, conteos por estrato |
| 2 | `scripts/02_poder.py` | Efecto mínimo detectable por estrato |
| 3 | `scripts/03_asignacion.py` | Sorteo estratificado 50/50 con semilla `20261124` |
| 4 | `sql/04_balance.sql` · `scripts/04_balance.py` | Integridad de la asignación y balance |
| 5 | `sql/05_resultados_controles.sql` | Carga de resultados y controles de llegada |
| 6 | `scripts/06_analisis.py` | Análisis del plan: ITT, estratos, Holm, política, mecanismo, LATE, sensibilidad |
| 7 | `scripts/05_figuras_diseno.py` · `scripts/07_figuras_resultados.py` | Figuras (SVG) |
| 8 | `scripts/08_validacion.py` | Validación contra los resultados potenciales: `python scripts/08_validacion.py simulacion/salidas/tarjetas_verdad.csv.gz` (la tabla de verdad se regenera con el paso S) |

**Entorno:** PostgreSQL 18; Python 3.12 (conda) con numpy 2.5, pandas 3.1, scipy 1.18 y statsmodels 0.15. Semillas: asignación `20261124`; permutaciones `20261125`. Los SQL se ejecutan con `psql` desde la raíz del proyecto (`psql -d <base> -f sql/01_elegibilidad_estratos.sql`), porque usan `\copy` con rutas relativas; antes se descomprimen los `.csv.gz` de `data/` y se carga la base del mes 0 con `sql/00_carga_mes0.sql`. Los scripts de Python se corren también desde la raíz.

**Huellas SHA-256**, en el orden en que se fijaron:

| Archivo | SHA-256 |
|---|---|
| `data/tarjetas_diseno_mes0.csv.gz` | `A6323A1F7D56D0E61C120A033FEC306EF7C42D64BE71ACBA5469339D7AF22319` |
| `outputs/asignacion_id_grupo.csv` | `8F454F6F9B13FE4A5C6C481FA67731D46E3B65403BDDFEA66CF3CB97A8FD7854` |
| `docs/plan_preregistrado.md` | `F23DCE508514DCDA49761E5DDE6CA8DF3FE2175394E4B9C37772D65B011AA421` |
| `data/tarjetas_resultados_12m.csv.gz` | `2CFA0224DAF3D466F525E710B7129948C69988A5F694C6FE7FB570C597F3355E` |

Al regenerar los `.gz` con la simulación, el contenido es idéntico pero los bytes comprimidos pueden variar; [`simulacion/README.md`](simulacion/README.md) registra también la huella del contenido descomprimido.

```
coffee_bank_portafolio/
├── README.md                   ← este documento
├── simulacion/                 generador de datos, entregas y metodología
├── data/                       base del mes 0 y resultados a 12 meses
├── docs/
│   ├── plan_preregistrado.md   plan congelado
│   ├── diccionario_tarjetas_observada.md
│   ├── fuentes.md              evidencia pública usada
│   └── figuras/
├── sql/                        carga, preparación y controles
├── scripts/                    poder, asignación, balance, análisis, figuras y validación
└── outputs/                    tablas intermedias y resultados
```

---

## Referencias

- Castellanos, S. G., Jiménez Hernández, D., Mahajan, A., Alcaraz Prous, E. y Seira, E. *Contract Terms, Employment Shocks, and Default in Credit Cards*. NBER WP 24849, rev. noviembre 2024. https://www.nber.org/system/files/working_papers/w24849/revisions/w24849.rev4.pdf
- Banco de México. *Indicadores básicos de tarjetas de crédito*, junio de 2025.
- INEGI y CNBV. *Encuesta Nacional de Inclusión Financiera (ENIF) 2024*, microdatos.
- Angrist, J. D. y Pischke, J.-S. (2015). *Mastering 'Metrics: The Path from Cause to Effect*. Princeton University Press.
- Gujarati, D. N. y Porter, D. C. (2010). *Econometría*, 5a. ed. McGraw-Hill.
- Austin, P. C. (2009). Balance diagnostics for comparing the distribution of baseline covariates between treatment groups in propensity-score matched samples. *Statistics in Medicine*, 28(25), 3083–3107.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
