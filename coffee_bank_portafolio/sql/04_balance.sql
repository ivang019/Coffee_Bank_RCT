-- ===========================================================================
-- Paso 4 del diseño: cargar la asignación y revisar el balance
-- ===========================================================================
-- Requiere haber corrido antes:
--   sql/01_elegibilidad_estratos.sql   (crea la tabla elegibles)
--   scripts/03_asignacion.py           (crea outputs/asignacion_id_grupo.csv)
--
-- Cómo correrlo: con psql, desde la carpeta raíz del proyecto:
--
--   psql -d <tu_base> -f sql/04_balance.sql
--
-- Aquí se hacen los controles de integridad y la tabla de promedios por grupo.
-- Las diferencias estandarizadas y pruebas formales están en scripts/04_balance.py.
-- ===========================================================================

\encoding UTF8


-- ---------------------------------------------------------------------------
-- 1. Cargar la asignación
-- ---------------------------------------------------------------------------
-- CHECK es una regla que la tabla obliga a cumplir: si algún renglón trae un
-- grupo distinto de 'oferta' o 'control', la carga falla.

DROP TABLE IF EXISTS asignacion;

CREATE TABLE asignacion (
    id_tarjeta bigint PRIMARY KEY,
    grupo      text   NOT NULL CHECK (grupo IN ('oferta', 'control'))
);

\copy asignacion FROM 'outputs/asignacion_id_grupo.csv' WITH (FORMAT csv, HEADER true)


-- ---------------------------------------------------------------------------
-- 2. Control de integridad
-- ---------------------------------------------------------------------------
-- FULL OUTER JOIN conserva las filas de AMBAS tablas aunque no encuentren
-- pareja. Si una elegible no fue asignada, su lado de asignacion queda NULL;
-- si se asignó una tarjeta que no es elegible, su lado de elegibles queda NULL.
-- Las dos columnas deben dar 0.

SELECT
    COUNT(*) FILTER (WHERE a.id_tarjeta IS NULL) AS elegibles_sin_asignar,
    COUNT(*) FILTER (WHERE e.id_tarjeta IS NULL) AS asignadas_no_elegibles
FROM elegibles AS e
FULL OUTER JOIN asignacion AS a
    ON e.id_tarjeta = a.id_tarjeta;


-- ---------------------------------------------------------------------------
-- 3. Reparto por estrato
-- ---------------------------------------------------------------------------
-- Cada estrato debe quedar 50/50 (±1 tarjeta cuando el total es impar).

SELECT
    e.estrato,
    COUNT(*) FILTER (WHERE a.grupo = 'oferta')  AS oferta,
    COUNT(*) FILTER (WHERE a.grupo = 'control') AS control,
    ROUND(100.0 * COUNT(*) FILTER (WHERE a.grupo = 'oferta') / COUNT(*), 2) AS pct_oferta
FROM elegibles AS e
JOIN asignacion AS a
    ON e.id_tarjeta = a.id_tarjeta
GROUP BY e.estrato
ORDER BY e.estrato;


-- ---------------------------------------------------------------------------
-- 4. Promedios del mes 0 por grupo (tabla de balance)
-- ---------------------------------------------------------------------------
-- Si la moneda funcionó, oferta y control deben tener promedios casi iguales.
-- Para variables 0/1, el promedio es la proporción (AVG(formal) = % formales).

SELECT
    a.grupo,
    COUNT(*)                                AS tarjetas,
    ROUND(AVG(e.edad), 1)                   AS edad,
    ROUND(AVG(e.ingreso_mensual), 0)        AS ingreso_mensual,
    ROUND(AVG(e.formal), 3)                 AS prop_formal,
    ROUND(AVG(e.score_buro), 1)             AS score_buro,
    ROUND(AVG(e.limite), 0)                 AS limite,
    ROUND(AVG(e.saldo_previo), 0)           AS saldo_previo,
    ROUND(AVG(e.uso_previo), 3)             AS uso_previo,
    ROUND(AVG(e.carga_previa), 3)           AS carga_previa,
    ROUND(AVG(e.nomina_en_banco), 3)        AS prop_nomina_banco,
    ROUND(AVG(e.tarjetas_otros_bancos), 2)  AS tarjetas_otros_bancos
FROM elegibles AS e
JOIN asignacion AS a
    ON e.id_tarjeta = a.id_tarjeta
GROUP BY a.grupo
ORDER BY a.grupo DESC;
