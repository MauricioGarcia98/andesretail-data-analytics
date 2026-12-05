-- Consultas del dashboard ejecutivo (Databricks AI/BI). Cada bloque = un dataset del dashboard.
-- Diseño: arriba KPIs (lo que Dirección mira en 5 segundos), al medio tendencia, abajo el detalle para actuar.

-- [kpi_mes] Venta neta, margen % y ticket promedio del último mes vs. mes anterior
SELECT MEASURE(`Venta neta`) venta_neta, MEASURE(`Margen pct`) margen_pct, MEASURE(`Ticket promedio`) ticket_prom, Mes
FROM andes_analytics.analytics.mv_ventas GROUP BY Mes ORDER BY Mes DESC LIMIT 2;

-- [tendencia] Venta neta semanal por provincia
SELECT date_trunc('WEEK', Fecha) semana, Provincia, MEASURE(`Venta neta`) venta_neta
FROM andes_analytics.analytics.mv_ventas GROUP BY ALL;

-- [categorias] Margen por categoría (barra horizontal ordenada)
SELECT Categoria, MEASURE(`Venta neta`) venta_neta, MEASURE(`Margen pct`) margen_pct
FROM andes_analytics.analytics.mv_ventas GROUP BY ALL ORDER BY venta_neta DESC;

-- [alerta_tiendas] Tiendas sin ventas ayer en horario comercial (lección de T-02)
SELECT t.store_id, t.nombre FROM andes_analytics.analytics.dim_tienda t
WHERE t.store_id NOT IN (SELECT store_id FROM andes_analytics.analytics.fct_ventas WHERE fecha = current_date() - 1);

-- [conciliacion] Diferencia contra Finanzas (debe ser ~0)
SELECT fecha, sum(diferencia) diferencia FROM andes_analytics.analytics.mart_conciliacion_finanzas GROUP BY 1 ORDER BY 1 DESC LIMIT 30;
