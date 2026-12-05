# AndesRetail · Laboratorio de Data Analytics (dbt + DuckDB/Databricks + Metric Views + Genie)

> 12 meses de ventas de una cadena de 40 supermercados (1,4 M líneas). Modelo estrella en dbt, **7 tickets de negocio reales resueltos de punta a punta** y un dashboard/autoservicio con IA sobre una capa semántica.

## Tres hallazgos
1. **"El dashboard no cuadra con Finanzas"**: no era un bug de datos sino de definición. El dashboard sumaba venta bruta (+2,04%); se creó una única métrica `venta_neta` con test automático de conciliación.
2. **El cupón del 15% funcionó... y perdió plata**: +13,9% de compras por cliente (p = 0,00007), pero la venta incremental fue negativa (−15,5 M ARS) con 34 M ARS de descuento.
3. **Bebidas es elástica (≈ −1,14)**: tras el aumento de +18%, las unidades cayeron 21,5% mientras el resto se mantuvo; la facturación de la categoría bajó.

![A/B test](output/T03_ab_test.png)
![Elasticidad](output/T07_elasticidad.png)

## Tickets
| # | Pregunta | Técnica |
|---|---|---|
| T-01 | ¿Por qué no cuadra con Finanzas? | conciliación + definición de métricas |
| T-02 | ¿Por qué cayó Salta? | desagregación, detección de anomalía operativa |
| T-03 | ¿Funcionó el cupón? | A/B test, test z, impacto económico |
| T-04 | ¿Retenemos clientes nuevos? | cohortes (evitando censura por izquierda) |
| T-05 | ¿Quiénes son los mejores clientes? | RFM |
| T-06 | ¿Qué se compra junto? | market basket (lift) |
| T-07 | ¿El aumento nos hizo perder volumen? | elasticidad, diferencia en diferencias |

Detalle completo: [tickets/TICKETS.md](tickets/TICKETS.md) · Métricas: [docs/metricas.md](docs/metricas.md) · Tutorial: [docs/tutorial/TUTORIAL.md](docs/tutorial/TUTORIAL.md)

## Correrlo (gratis, local)
```bash
pip install -r requirements.txt
python generator/gen_analytics.py --out data --customers 1500 --tickets-per-day 150
cd dbt/andes_analytics && DBT_PROFILES_DIR=. dbt build --target local && cd ../..
python analyses/tickets.py
```
En Databricks: mismo dbt con `--target databricks`, Metric View (`dashboards/metric_view_ventas.yaml`), dashboard AI/BI y Genie (`dashboards/`).

Autor: **Mauricio Nahuel García** · [LinkedIn](https://www.linkedin.com/in/nahuel-garcía-data)
