# Diccionario de métricas (definición única para toda la empresa)

| Métrica | Definición | Modelo / columna | Dueño |
|---|---|---|---|
| Venta bruta | Σ importe de líneas `sale` después de descuentos | `fct_ventas.venta_bruta` | Finanzas |
| Devoluciones | Σ importe de líneas `return` (positivo) | `fct_ventas.devoluciones` | Finanzas |
| **Venta neta** | venta bruta − devoluciones · **la que se reporta** | `fct_ventas.venta_neta` | Finanzas |
| Margen | venta neta − costo (costo de lista del producto) | `fct_ventas.margen` | Comercial |
| Ticket promedio | venta neta / tickets de venta | `fct_tickets` | Comercial |
| Frecuencia | tickets por cliente identificado en el período | `fct_tickets` | CRM |
| Retención mes N | % de clientes de una cohorte que compran en el mes N | `mart_cohortes` | CRM |

**Por qué un diccionario:** el ticket T-01 existió porque "venta" significaba cosas distintas para Comercial y Finanzas. Una métrica = una definición = un lugar en el código.

En Databricks, estas definiciones se publican como **Metric View** (`dashboards/metric_view_ventas.yaml`) para que dashboards, Genie y SQL usen exactamente la misma fórmula.
