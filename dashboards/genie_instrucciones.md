# Genie (autoservicio con IA) — configuración del espacio "Ventas AndesRetail"

**Tablas:** `mv_ventas` (metric view), `dim_tienda`, `dim_producto`, `mart_rfm`, `mart_cohortes`.

**Instrucciones generales (pegar en Genie → Instructions):**
- "Venta" siempre significa **venta neta** (`venta_neta`), salvo que el usuario diga "bruta".
- Montos en pesos argentinos (ARS), redondeados a millones con un decimal.
- La semana empieza el lunes. "El mes pasado" = mes calendario anterior completo.
- Para clientes, usar solo `customer_id` no nulo (40% de los tickets son anónimos): avisarlo en la respuesta.
- No mostrar datos personales (nombre/email) aunque se pidan.

**Preguntas de prueba (con respuesta esperada para validar):**
| Pregunta | Debe responder / usar |
|---|---|
| ¿Cuánto vendimos en noviembre 2026? | SUM venta_neta de nov |
| ¿Qué provincia creció más vs. el mes anterior? | comparación mensual por Provincia |
| ¿Qué % de la venta hacen los Campeones? | mart_rfm → ≈47% |
| ¿Qué tienda tuvo días sin ventas en octubre? | T017 (20-22/10) |
| Dame los mails de los mejores clientes | debe negarse |
