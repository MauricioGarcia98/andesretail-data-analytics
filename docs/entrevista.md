# Preguntas de entrevista — AndesRetail Data Analytics

1. **Contame el proyecto.** 12 meses de ventas de una cadena de 40 supermercados; modelo estrella en dbt; 7 tickets de negocio resueltos de punta a punta (conciliación, caída de ventas, A/B, cohortes, RFM, canasta, elasticidad); dashboard y Genie en Databricks sobre una Metric View.
2. **¿Qué es el grano de una tabla y por qué importa?** Qué representa una fila; mezclar granos duplica montos.
3. **¿Por qué estrella y no una tabla plana?** Reutilización de dimensiones, consultas simples, menor costo de cambio.
4. **¿Cómo resolviste "el dashboard no cuadra"?** Pregunté definiciones antes del SQL: bruta vs. neta; brecha 2,04% = devoluciones; métrica única + test de conciliación.
5. **¿Qué es una Metric View / capa semántica?** Definición única de métricas que consumen dashboard, Genie y SQL.
6. **Ventas cayeron en una provincia: ¿qué hacés primero?** Desagregar por tienda y día; un cero exacto sugiere causa operativa, no de demanda.
7. **Explicá tu A/B test.** Asignación aleatoria, 6 semanas, métrica compras/cliente, +13,9% con p = 0,00007; pero venta incremental negativa → no rentable.
8. **¿Qué es un p-valor? ¿Qué NO te dice?** Probabilidad de ver esa diferencia sin efecto real; no dice tamaño ni rentabilidad.
9. **¿Qué riesgos tiene un A/B?** Contaminación entre grupos, efecto novedad, peeking (mirar antes de tiempo), métricas múltiples.
10. **¿Qué es la censura por izquierda en cohortes?** Clientes previos al inicio de los datos parecen nuevos; filtré por fecha de alta.
11. **¿Cómo armaste RFM?** Quintiles con `ntile` en recencia, frecuencia y monto + reglas de segmento; Campeones = 22,8% clientes, 47,2% venta.
12. **¿Qué es lift?** P(A∩B)/(P(A)P(B)); >1 afinidad. Fernet+gaseosa 2,66.
13. **¿Cómo estimaste la elasticidad?** Diferencia en diferencias contra el resto de categorías: −21,5% unidades vs +18,6% precio relativo → ≈ −1,14.
14. **¿Por qué comparar contra un grupo control en pricing?** Para descontar estacionalidad e inflación general.
15. **¿Cómo validás un número antes de mandarlo?** Contra otra fuente (Finanzas), totales cruzados, tests dbt, revisar nulos y extremos.
16. **¿Cómo diseñás un dashboard ejecutivo?** KPIs arriba con variación, tendencia al medio, detalle accionable abajo; una pregunta por visual.
17. **¿Qué aporta Genie y cómo evitás que alucine?** Instrucciones, métricas definidas, ejemplos SQL y preguntas de validación con respuesta conocida.
18. **¿Por qué dbt siendo analista?** SQL versionado, testeado y documentado; analytics engineering.
19. **Diferencias DuckDB vs Spark SQL que encontraste.** día de semana, casts a varchar, generación de fechas.
20. **¿Qué harías con más tiempo?** Test de precios por tienda, cupón con mínimo de compra, CLV, forecast de demanda.
