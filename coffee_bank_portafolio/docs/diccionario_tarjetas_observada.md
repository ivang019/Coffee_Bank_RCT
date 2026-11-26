# Diccionario: base de diseño (mes 0)

Archivo `data/tarjetas_diseno_mes0.csv.gz`: base sintética de Coffee Bank (banco ficticio), 300,000 tarjetas y 46 columnas, **solo con información disponible antes del experimento (mes 0)**. No incluye elegibilidad, estratos, asignación, aceptación ni resultados: el diseño lo define el analista. El mecanismo generador se describe aparte, en [`simulacion/README.md`](../simulacion/README.md).

Tras la asignación, la simulación devuelve la tabla observada con las columnas del final ("Columnas que llegarán tras la asignación").

## Perfil individual (de la ENIF 2024)
| Variable | Contenido |
|---|---|
| `llave_enif` | Identificador de la persona de la ENIF usada como perfil de partida |
| `sexo` | hombre / mujer |
| `edad` | Años |
| `escolaridad` | ninguno, basica, media_tecnica, media_superior, licenciatura, posgrado, no_sabe |
| `estado_conyugal` | union_libre, separado, divorciado, viudo, casado, soltero |
| `condicion_actividad` | trabaja, busca_trabajo, jubilado, estudiante, hogar, limitacion, otra |
| `posicion_ocupacion` | empleado, jornalero, ayudante, empleador, cuenta_propia, sin_pago, no_aplica |
| `ingreso_mensual` | Ingreso individual por trabajo, mensual, en pesos |
| `ingreso_imputado` | 1 si el ingreso se imputó (sin ingreso laboral o sin respuesta) |
| `ingreso_bajo_piso` | 1 si el ingreso declarado estaba por debajo de 7,500 y se llevó a ese piso |
| `ingreso_variable` | 1 si el ingreso es variable |
| `formal` | 1 si tiene servicios médicos por su trabajo (IMSS, ISSSTE, ISSSTE estatal, PEMEX/Defensa/Marina) |
| `indigena` | 1 si se autoadscribe indígena |
| `region` | noroeste, noreste, occidente_bajio, cdmx, centro_sur_oriente, sur |
| `tam_localidad` | 1: 100 mil habitantes o más; 2: 15–99 mil; 3: 2.5–15 mil; 4: menos de 2,500 |
| `smartphone`, `cuenta_nomina`, `cuenta_ahorro`, `cuenta_app_no_bancaria`, `usa_app_banco` | 1 si tiene / usa |
| `tarjeta_departamental`, `credito_nomina`, `credito_personal`, `credito_automotriz`, `credito_vivienda`, `credito_app` | 1 si tiene ese crédito |
| `atraso_tarjeta_desde_jun23` | 1 si se atrasó con su tarjeta bancaria desde junio de 2023 |
| `usos_tarjeta_mes` | Veces al mes que usa la tarjeta (0.5 = menos de una vez) |
| `rechazo_credito_previo` | 1 si alguna vez le rechazaron un crédito |
| `credito_ante_sobregasto` | 1 si usó crédito para cubrir un gasto mayor a su ingreso |

## Variables bancarias (sintéticas)
| Variable | Contenido |
|---|---|
| `nomina_en_banco` | 1 si cobra su nómina en Coffee Bank |
| `tarjetas_otros_bancos` | Número de tarjetas en otros bancos |
| `productos_banco` | Número de productos con Coffee Bank |
| `consultas_buro_6m` | Consultas al buró en los últimos 6 meses |
| `pct_saldo_promociones` | Proporción del saldo en promociones a meses |

## Producto e historial previo al experimento
| Variable | Contenido |
|---|---|
| `id_tarjeta` | Identificador |
| `tipo_tarjeta` | Clasica, Oro, Platino |
| `limite` | Límite de crédito, pesos |
| `antiguedad` | <6, 6-11, 12-23, 24+ (meses) |
| `aumento_reciente` | 1 si tuvo un aumento de límite en los últimos 6 meses |
| `tipo_pago` | totalero (paga el total), revolvente (más del mínimo, no el total), minimo |
| `atraso_6m` | 1 si tuvo atraso en los últimos 6 meses |
| `saldo_previo` | Saldo, pesos |
| `uso_previo` | Saldo / límite |
| `carga_previa` | Saldo / ingreso mensual |
| `score_buro` | Puntaje de buró (400–850) |

## Columnas que llegarán tras la asignación
No están en la base de diseño.

### Diseño (lo define el usuario)
| Variable | Contenido |
|---|---|
| `grupo` | oferta / control, según la asignación propia del usuario |
| Elegibilidad, estratos | Según el plan del usuario |

### Resultados a 12 meses (los devuelve la simulación para las tarjetas asignadas)
| Variable | Contenido |
|---|---|
| `acepta_oferta` | 1 si aceptó el aumento (solo grupo oferta) |
| `limite_12m` | Límite al mes 12 |
| `saldo_12m` | Saldo al mes 12 |
| `incumple_12m` | 1 si llegó a 90+ días de atraso en 12 meses |
| `exposicion` | Saldo expuesto al incumplir (solo si incumple) |
| `valor_neto_12m` | Intereses − costo de fondeo − pérdida, pesos, 12 meses |
