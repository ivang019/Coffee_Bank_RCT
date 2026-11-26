# Metodología de simulación: cartera de tarjetas de Coffee Bank y experimento de aumento de línea

> **Datos sintéticos.** **Coffee Bank** es un banco **ficticio**. Esta base no contiene clientes, cuentas ni resultados reales de ninguna institución financiera. Se construyó con microdatos y agregados **públicos** de México (INEGI, Banco de México) y con evidencia académica publicada. La cartera de Coffee Bank se calibró con cifras públicas de un banco grande de México, publicadas por Banxico. Este proyecto no está afiliado a ninguna institución ni usa información privada.

## Resumen
La simulación construye la cartera de tarjetas de crédito de Coffee Bank y el **comportamiento de cada cliente durante 12 meses** en dos escenarios: si recibe una **oferta de aumento de 25% en su límite** y si no la recibe.

El **diseño del experimento no forma parte de la simulación.** El analista recibe una **base de diseño** con información del mes 0, define por su cuenta la elegibilidad, la estratificación, el tamaño de muestra y la asignación aleatoria, y entrega su asignación. La simulación le devuelve **solo** la tabla observada que corresponde a esa asignación: lo que habría visto el banco.

Así se separan los dos papeles, como en un experimento real. Quien analiza no conoce el mecanismo, y quien simula no decide el diseño.

| | |
|---|---|
| Tarjetas simuladas | 300,000 |
| Base de diseño (mes 0) | 46 variables previas al experimento |
| Tratamiento posible | Oferta de +25% de límite, que el cliente acepta o no |
| Horizonte de resultados | 12 meses |
| Resultado principal | Valor neto por tarjeta: intereses − costo de fondeo − pérdidas |
| Semilla | 20261123 |

## 1. Por qué datos sintéticos y cómo se anclan a la realidad
Los datos de tarjetas a nivel cliente son privados. En lugar de inventar todo, cada pieza se ancla en la mejor fuente pública disponible, y lo que no tiene fuente se declara como **supuesto** y se prueba en un análisis de sensibilidad.

| Pieza | Fuente | Tipo |
|---|---|---|
| Perfil individual de los tarjetahabientes | **ENIF 2024** (INEGI y CNBV): 2,196 personas con tarjeta de crédito bancaria | Microdatos públicos |
| Composición de la cartera: tipos de tarjeta, límites, saldos, clientes que pagan el total contra los que financian | **Banxico**, *Indicadores básicos de tarjetas de crédito*, junio de 2025, cifras por institución | Agregados públicos |
| Reacción de la deuda a un aumento de límite | **Castellanos, Jiménez-Hernández, Mahajan, Alcaraz Prous y Seira**, *Contract Terms, Employment Shocks, and Default in Credit Cards*, NBER WP 24849, revisión de 2024 | Evidencia académica con datos de un banco mexicano |
| Pago mínimo regulatorio; tratamiento como oferta | Banxico, Circular 34/2010, que no regula aumentos de límite. Contratos de adhesión que exigen aceptación expresa | Regulación |
| Riesgo, aceptación de la oferta, pérdidas y costos | Supuestos explícitos | Supuestos |

## 2. Proceso generador
El orden respeta la línea de tiempo: primero el mes 0, luego la asignación, que hace el analista, y al final los resultados.

```
Perfiles ENIF ──► Cartera de Coffee Bank ──► Historial de 6 meses ──► BASE DE DISEÑO (mes 0)
(individuos)      (tipo, límite)              (pago, uso, atrasos)          │
                                                                            ▼
                                              El analista define elegibilidad, estratos y asignación
                                                                            │
Resultados potenciales a 12 meses ◄── Reacción del cliente ◄── Con oferta / sin oferta
(saldo, incumplimiento, valor)          (acepta, usa más línea)             │
            │                                                               ▼
            └──────────────► TABLA OBSERVADA: el resultado del escenario asignado a cada tarjeta
```

### 2.1 Perfiles individuales (ENIF 2024)
- Se sortean 300,000 tarjetas **con reemplazo** entre las 2,196 personas de la ENIF que tienen tarjeta bancaria, ponderadas por su factor de expansión. Se añade ruido a la edad (±2 años) y al ingreso (10%), para que no haya filas idénticas.
- **28 variables individuales:**
  - demografía: sexo, edad, escolaridad, estado civil, autoadscripción indígena;
  - trabajo: condición de actividad, posición en la ocupación, ingreso por trabajo, si el ingreso es variable, empleo formal;
  - ubicación: región y tamaño de localidad;
  - relación con bancos: nómina, ahorro, cuentas en apps, uso de banca móvil;
  - otros créditos;
  - historial: atrasos previos, frecuencia de uso, rechazos.
- **Ingreso:** es el ingreso por trabajo que declara la persona, convertido a mensual. Cuando faltaba, el 22% de los perfiles, se imputó con personas similares en escolaridad y edad. Se aplicó un piso de 7,500 pesos al mes.

### 2.2 Cartera de Coffee Bank (calibrada con Banxico)
- **Tipo de tarjeta:** Clásica, Oro o Platino, asignada según el ingreso, con la mezcla publicada para el banco de referencia.
- **Límite de crédito:** reproduce el promedio publicado por tipo de tarjeta y crece con el ingreso dentro de cada tipo.
- **Forma de pago:**
  - *totalero*: paga el total cada mes;
  - *revolvente*: paga más que el mínimo, pero no el total;
  - *mínimo*: paga solo el pago mínimo.

  Se asigna con un índice de restricción de liquidez que combina ingreso, atrasos previos, informalidad, ingreso variable y uso de crédito ante imprevistos. Se calibra a la proporción publicada.
- **Uso de la línea y saldo:** se calibran para reproducir el saldo promedio por tarjeta y la parte del saldo que corresponde a quienes financian.
- **Historial de 6 meses:** antigüedad, aumentos recientes de límite y atrasos.
- **Variables bancarias sintéticas**, sin fuente pública: nómina en el banco, tarjetas en otros bancos, número de productos, consultas al buró y proporción del saldo en promociones.

### 2.3 Base de diseño (mes 0)
La base que recibe el analista tiene las **46 variables previas al experimento**: las de 2.1 y 2.2. No incluye elegibilidad, estratos, asignación, aceptación ni resultados.

### 2.4 Mecanismo causal: qué cambia con la oferta
Se calcula para **las 300,000 tarjetas**, así que sirve para cualquier regla de elegibilidad que defina el analista.

1. **Aceptación:** 40% de los totaleros, 65% de los revolventes y 75% de quienes pagan el mínimo. Es un supuesto: quien tiene más restricción de liquidez acepta más.
2. **Reacción de la deuda:** por cada peso de aumento, la deuda a 12 meses sube según la antigüedad y la forma de pago.

   | Forma de pago | 6 a 11 meses | 12 a 23 meses | 24 o más meses |
   |---|---|---|---|
   | Mínimo | **0.69** | 0.55 | 0.40 |
   | Revolvente | 0.35 | 0.25 | 0.15 |
   | Totalero | 0.10 | 0.06 | **0.03** |

   Los valores en negritas y el promedio de 0.32 provienen de Castellanos y coautores. Los valores intermedios son interpolación propia, con variación entre clientes.
3. **Riesgo de incumplimiento a 12 meses:** un modelo logístico en el que influyen el uso de la línea, la carga de deuda sobre el ingreso, la forma de pago, el ingreso, la antigüedad, los atrasos previos, la informalidad, el ingreso variable, tener la nómina en el banco y las consultas al buró. También incluye un componente de riesgo **no observado** y choques de ingreso.

   El aumento de límite mueve el riesgo por dos canales opuestos:
   - **más deuda**, que aumenta la carga y el riesgo;
   - **menor uso de la línea**, que da más margen de liquidez y reduce el riesgo.
4. **Valor neto a 12 meses:**
   - intereses: 37.3% anual sobre el saldo de quienes financian;
   - menos el costo de fondeo: 8% anual;
   - menos la pérdida si hay incumplimiento: 80% de la exposición. La exposición incluye la mitad de la línea disponible, porque quien va a incumplir suele usar más su crédito antes.

Los dos escenarios, con y sin oferta, usan **los mismos números aleatorios**, de modo que la diferencia entre ellos es el efecto causal para cada tarjeta.

### 2.5 De la asignación a la tabla observada
1. El analista entrega un archivo con `id_tarjeta` y `grupo` (`oferta` o `control`).
2. A cada tarjeta asignada se le pega el resultado de **su** escenario: el de "con oferta" si está en el grupo de oferta y el de "sin oferta" si está en control. La aceptación solo existe en el grupo de oferta.
3. Se entrega la tabla observada, que el analista une con su base de diseño por `id_tarjeta`: `id_tarjeta`, `grupo`, `acepta_oferta`, `limite_12m`, `saldo_12m`, `incumple_12m`, `exposicion` y `valor_neto_12m`.

El otro escenario de cada tarjeta, el riesgo oculto y las probabilidades **no se entregaron** al analista hasta la etapa de validación.

## 3. Calibración: objetivos y resultados

| Indicador | Objetivo (fuente pública) | Simulado |
|---|---|---|
| Mezcla Clásica / Oro / Platino | 7.3 / 85.3 / 7.4% | 7.3 / 85.3 / 7.4% |
| Límite promedio por tipo | 62 / 64 / 199 mil pesos | 62 / 64 / 199 mil pesos |
| Saldo promedio por tarjeta | 26,953 pesos | 26,953 pesos |
| Tarjetas que financian (no totaleros) | 31.4% | 31.4% |
| Parte del saldo de quienes financian | 58.3% | 58.3% |
| Pagan solo el mínimo, entre quienes financian | 25.5% | 25.5% |
| Incumplimiento a 12 meses sin oferta* | 4.0% (supuesto) | 4.0% |

\* Entre las tarjetas con antigüedad de 6 meses o más, sin aumento reciente y sin atraso. Esta regla de referencia solo se usa para calibrar el nivel de riesgo y no obliga al diseño del analista.

**Comprobaciones de coherencia, en el mismo grupo de referencia y sin oferta:**
- Incumplimiento: 7.9% con atraso previo contra 3.3% sin atraso previo.
- Financian: 35.8% de los informales contra 27.5% de los formales.
- Uso promedio de la línea: 21% en totaleros, 70% en revolventes y 88% en quienes pagan el mínimo.

## 4. El efecto verdadero en la simulación
*Esta sección estuvo sellada durante todo el análisis. Se publica después de la validación.*

Efecto verdadero de **ofrecer** el aumento sobre el valor neto a 12 meses, en pesos por tarjeta, calculado con los dos resultados potenciales de cada una de las 230,759 tarjetas elegibles:

| Forma de pago | 6 a 11 meses | 12 a 23 meses | 24 o más meses |
|---|---:|---:|---:|
| Totalero | −61 | −27 | −20 |
| Revolvente | −541 | −123 | **+81** |
| Mínimo | −3,381 | −2,135 | −1,258 |

- **Promedio de todas las elegibles: −154.**
- Incumplimiento a 12 meses: +0.04 puntos porcentuales con la oferta, sobre una base de 4.0%.
- Aceptación media: 48%. Entre quienes aceptan, el efecto promedio es −320.

La comparación con lo estimado por el analista está en la sección 7 del [README principal](../README.md).

## 5. Limitaciones
1. **El efecto causal está determinado por los supuestos.** Una simulación calibrada muestra cómo **diseñar y analizar** un experimento, no cuál sería el efecto real.
2. **Reacción de la deuda:** proviene de una población de bajo ingreso y de una estimación observacional, no de un experimento sobre límites. Los valores intermedios son interpolados.
3. **Ingreso:** es autodeclarado y laboral, con imputación y piso. No es el ingreso que verifica un banco.
4. **Perfiles repetidos:** 2,196 perfiles se repiten unas 137 veces en promedio, con ruido.
5. **Supuestos sin fuente:** la aceptación, los coeficientes de riesgo, la severidad, el uso de la línea antes de incumplir, el costo de fondeo, la antigüedad y las cinco variables bancarias sintéticas.
6. **Componentes omitidos:** anualidades y comisiones de intercambio, lo que subestima el valor de quienes pagan el total; cancelaciones; meses sin intereses; dinámica mensual.
7. **La base de diseño** se derivó de una versión anterior que ya incluía una asignación propia de la simulación. Esa asignación y sus resultados se descartaron. Las 46 variables del mes 0 y los resultados potenciales no dependen de ella.

## 6. Reproducibilidad
Todo se corre desde la raíz del proyecto, en Python 3.12 con numpy y pandas.

**1. Descargar la entrada.** Microdatos de la ENIF 2024 (INEGI y CNBV): https://www.inegi.org.mx/contenidos/programas/enif/2024/microdatos/enif_2024_bd_csv.zip

SHA-256 esperado del zip: `00e4b0b42775276b2da236a5bba8c64dc5a92c289908a4727dec93dc7684f039`

**2. Generar la cartera y los resultados potenciales** (semilla 20261123; unos 2 minutos):

```
python simulacion/generar_base_tarjetas.py <ruta a enif_2024_bd_csv.zip>
```

Escribe en `simulacion/salidas/` la tabla de verdad (`tarjetas_verdad.csv.gz`, con los dos escenarios de cada tarjeta) y el reporte de calibración. La tabla de verdad no se incluye en el repositorio: pesa 44 MB y se regenera con este paso. Una copia del reporte está en [`calibracion_tarjetas.json`](calibracion_tarjetas.json).

**3. Entregar la base de diseño al analista:**

```
python simulacion/entregar.py mes0 simulacion/salidas/tarjetas_verdad.csv.gz data/tarjetas_diseno_mes0.csv.gz
```

**4. Entregar la tabla observada**, una vez que el analista entrega su asignación:

```
python simulacion/entregar.py observada simulacion/salidas/tarjetas_verdad.csv.gz outputs/asignacion_id_grupo.csv data/tarjetas_resultados_12m.csv.gz
```

**Verificación.** Se regeneró todo desde cero. La tabla de verdad coincide valor por valor con la original, y las dos entregas reproducen exactamente el contenido de los archivos de `data/`. Como la huella de un `.gz` también depende de los detalles de la compresión, se registra la huella del **contenido descomprimido**:

| Archivo | SHA-256 del contenido descomprimido |
|---|---|
| `data/tarjetas_diseno_mes0.csv.gz` | `A4742B8D1EA50689AF97651CBBEDC4880F1D360F6EA933744A4B46EAC32BD011` |
| `data/tarjetas_resultados_12m.csv.gz` | `430B62182415F12B47BB6B274A62E1EA05C756C049DC9C18131E89A7AD0B06B0` |

**Nota de diseño.** El generador conserva una asignación interna de una versión anterior. No se guarda ni se usa: se mantiene solo porque consume números aleatorios, y quitarla cambiaría toda la base generada con la semilla fija.

Las cifras públicas usadas están citadas arriba, con su fuente y fecha.

## 7. Diccionario de la base de diseño (mes 0)
| Grupo | Variables |
|---|---|
| Perfil individual (ENIF) | `llave_enif`, `sexo`, `edad`, `escolaridad`, `estado_conyugal`, `condicion_actividad`, `posicion_ocupacion`, `ingreso_mensual`, `ingreso_imputado`, `ingreso_bajo_piso`, `ingreso_variable`, `formal`, `indigena`, `region`, `tam_localidad`, `smartphone`, `cuenta_nomina`, `cuenta_ahorro`, `cuenta_app_no_bancaria`, `usa_app_banco`, `tarjeta_departamental`, `credito_nomina`, `credito_personal`, `credito_automotriz`, `credito_vivienda`, `credito_app`, `atraso_tarjeta_desde_jun23`, `usos_tarjeta_mes`, `rechazo_credito_previo`, `credito_ante_sobregasto` |
| Bancarias sintéticas | `nomina_en_banco`, `tarjetas_otros_bancos`, `productos_banco`, `consultas_buro_6m`, `pct_saldo_promociones` |
| Producto e historial | `id_tarjeta`, `tipo_tarjeta`, `limite`, `antiguedad`, `aumento_reciente`, `tipo_pago`, `atraso_6m`, `saldo_previo`, `uso_previo`, `carga_previa`, `score_buro` |
| Columnas que se agregan tras la asignación | `grupo`, `acepta_oferta`, `limite_12m`, `saldo_12m`, `incumple_12m`, `exposicion`, `valor_neto_12m` |
