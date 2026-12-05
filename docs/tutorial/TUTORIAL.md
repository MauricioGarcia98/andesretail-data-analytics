# Tutorial AndesRetail · Data Analytics (de cero, explicando el porqué de todo)

> Rol: **Data Analyst / Analytics Engineer**. No construís pipelines de ingesta (eso es el otro proyecto): recibís datos y respondés preguntas de negocio que cambian decisiones.

## Índice
1. Conceptos que necesitás · 2. Preparar el entorno · 3. Generar 12 meses de historia · 4. Modelo dimensional con dbt · 5. Resolver tickets · 6. Llevarlo a Databricks (Azure): tablas, Metric View, dashboard y Genie · 7. Errores comunes · 8. Cómo presentarlo

---

## 1. Conceptos
**Modelo dimensional (estrella).** Una tabla de **hechos** (eventos medibles: cada línea de venta) rodeada de **dimensiones** (contexto: fecha, tienda, producto, cliente). ¿Por qué no una tabla gigante? Porque las dimensiones cambian poco y se reutilizan; el hecho es enorme y crece. Consultas simples y rápidas: `hecho JOIN dimensión GROUP BY atributo`.

**Grano.** Qué representa UNA fila. `fct_ventas` = una línea de ticket; `fct_tickets` = un ticket. Mezclar granos es el error #1 (sumar el total del ticket en cada línea → venta multiplicada).

**Métrica vs. dimensión.** Métrica = número que se agrega (venta, unidades). Dimensión = por qué se corta (provincia, mes).

**Capa semántica / Metric View.** La fórmula de "venta neta" se define UNA vez y todos (dashboard, Genie, SQL) la usan. Evita el ticket T-01.

**Experimento A/B.** Dos grupos asignados **al azar**; la única diferencia es el tratamiento → la diferencia de resultados es causal. Sin azar, no hay causalidad (los que eligen usar un cupón ya eran mejores clientes).

**p-valor.** Probabilidad de ver una diferencia así de grande si el tratamiento NO tuviera efecto. p < 0,05 → poco probable que sea casualidad. **No** dice si conviene económicamente.

**Cohorte.** Grupo que comparte un momento de inicio (mes de primera compra). Retención por cohorte = cuántos siguen comprando N meses después.

**RFM.** Recencia (hace cuánto compró), Frecuencia (cuántas veces), Monto (cuánto). Puntaje 1-5 en cada uno → segmentos accionables.

**Lift (canasta).** Cuánto más se compran juntos A y B de lo que dictaría el azar. Lift 2,6 = 2,6 veces más.

**Elasticidad precio.** % cambio de unidades / % cambio de precio. |e|>1 = elástica (subir precio baja la facturación).

**Diferencia en diferencias.** Compara el cambio en el grupo afectado contra el cambio en un grupo no afectado en el mismo período, para descontar estacionalidad/inflación.

---

## 2. Preparar el entorno (Codespaces, 2 núcleos alcanza)
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```
**Por qué DuckDB local:** es una base analítica que corre dentro de Python, sin servidor, y lee Parquet directo. Podés analizar 1,4 millones de filas en segundos gratis. En la nube usás exactamente el mismo dbt contra Databricks.

## 3. Generar 12 meses de historia
```bash
python generator/gen_analytics.py --out data                       # completo: ~8 min, 1,4 M líneas
python generator/gen_analytics.py --out data --customers 1500 --tickets-per-day 150   # rápido: ~1 min
```
Salida real (completo):
```
sales_lines          1,396,802 filas
stores                      40 filas
products                   149 filas
customers                8,000 filas
finance_cash_close      14,597 filas
```
Abrí `generator/gen_analytics.py`: arriba están documentados los eventos "plantados" (caída de una tienda, experimento, aumento de precio, combos). En la vida real no sabés qué hay en los datos: tratá de encontrarlos **antes** de leer el docstring.

## 4. Modelo dimensional con dbt
```bash
cd dbt/andes_analytics && export DBT_PROFILES_DIR=.
dbt build --target local
```
Salida real: `Done. PASS=26 WARN=0 ERROR=0`.
```
staging (vistas: renombrar/tipar)     marts (tablas)
stg_sales_lines  ─────────────────►  fct_ventas ─► fct_tickets ─► mart_rfm, mart_cohortes
stg_products / stores / customers ►  dim_producto, dim_tienda, dim_cliente, dim_fecha
stg_finance_cash_close ───────────►  mart_conciliacion_finanzas (+ test 0,5%)
```
Leé `fct_ventas.sql`: las tres definiciones (bruta, devoluciones, neta) están ahí y en ningún otro lugar.

## 5. Resolver los tickets
```bash
cd ../.. && python analyses/tickets.py          # genera output/*.png y output/resultados.json
```
Leé [`tickets/TICKETS.md`](../../tickets/TICKETS.md): cada ticket tiene pedido original, preguntas de aclaración, SQL, resultado, gráfico, conclusión y recomendación. **El método importa más que el número:**
1. Reformular el pedido en una pregunta medible.
2. Preguntar definiciones ("¿venta bruta o neta?", "¿qué período?").
3. Desagregar antes de explicar (T-02: una tienda, no la provincia).
4. Validar contra otra fuente (T-01: Finanzas).
5. Traducir a plata y a una acción (T-03: significativo ≠ rentable).

## 6. Llevarlo a Databricks (Azure)
> Usa el workspace del proyecto de ingeniería (o uno trial). 📸 capturas del portal: se agregan al ejecutar en tu suscripción.

**6.1 Catálogo y volumen**
```sql
CREATE CATALOG IF NOT EXISTS andes_analytics;
CREATE SCHEMA IF NOT EXISTS andes_analytics.raw;
CREATE VOLUME IF NOT EXISTS andes_analytics.raw.archivos;
```
**6.2 Subir los Parquet** (Catalog → `raw.archivos` → *Upload to this volume*, o por CLI):
```bash
for f in data/*.parquet; do databricks fs cp "$f" dbfs:/Volumes/andes_analytics/raw/archivos/; done
```
```sql
CREATE OR REPLACE TABLE andes_analytics.raw.sales_lines AS SELECT * FROM read_files('/Volumes/andes_analytics/raw/archivos/sales_lines.parquet');
-- repetir para stores, products, customers, finance_cash_close
```
**6.3 dbt contra Databricks**
```bash
export DATABRICKS_HOST=... DATABRICKS_HTTP_PATH=... DATABRICKS_TOKEN=...
cd dbt/andes_analytics && dbt build --target databricks
```
Las macros `raw()`, `date_spine()` e `is_weekend()` traducen lo que difiere entre DuckDB y Spark SQL.

**6.4 Metric View** — SQL Editor:
```sql
CREATE OR REPLACE VIEW andes_analytics.analytics.mv_ventas WITH METRICS LANGUAGE YAML AS $$
-- pegar el contenido de dashboards/metric_view_ventas.yaml
$$;
SELECT Provincia, MEASURE(`Venta neta`) FROM andes_analytics.analytics.mv_ventas GROUP BY ALL;
```
**6.5 Dashboard AI/BI** — *Dashboards → Create* → un dataset por bloque de `dashboards/dashboard_queries.sql`. Diseño: fila 1 KPIs (venta neta, margen %, ticket promedio con variación vs. mes anterior), fila 2 tendencia semanal por provincia, fila 3 margen por categoría + tabla de alertas de tiendas sin ventas + conciliación.
**Por qué ese orden:** Dirección mira 5 segundos (KPIs); Comercial busca la tendencia; Operaciones necesita la lista para actuar.

**6.6 Genie** — *Genie → New space* con las tablas e instrucciones de `dashboards/genie_instrucciones.md`. Probá las 5 preguntas de validación; si una falla, se mejora con instrucciones o *example SQL*, no "cruzando los dedos".

## 7. Errores comunes (y nuestros)
| Síntoma | Causa | Solución |
|---|---|---|
| Venta del dashboard 2% arriba de Finanzas | se sumó venta bruta | `venta_neta` (T-01) |
| Retención de diciembre altísima | censura por izquierda (clientes viejos parecen nuevos) | filtrar por fecha de alta (ver `mart_cohortes.sql`) |
| Fines de semana mal marcados al pasar a Databricks | DuckDB `dow` 0=domingo; Spark `dayofweek` 1=domingo | macro `is_weekend` |
| `cast(x as varchar)` falla en Databricks | Spark exige longitud | `cast(x as string)` |
| Gráfico semanal con caída al final | última semana incompleta | cortar en el último lunes completo (T-07) |
| `fct_tickets` con montos duplicados | mezcla de granos | agregar desde `fct_ventas` con `GROUP BY ticket_id` |
| A/B "significativo" pero se pierde plata | p-valor ≠ impacto económico | calcular venta incremental y costo (T-03) |
| Generador tarda 8 min | 1,4 M de líneas en Python puro | usar los parámetros "rápido" para practicar |

## 8. Cómo presentarlo
README con 3 hallazgos y sus gráficos, `tickets/TICKETS.md` como evidencia, post de LinkedIn (`../../POSTS_LINKEDIN.md`) y preguntas de entrevista (`docs/entrevista.md`).
