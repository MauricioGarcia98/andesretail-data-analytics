# Tickets de negocio resueltos (con datos reales del laboratorio)

> Así llegan los pedidos en una empresa: ambiguos, apurados y a veces con la hipótesis equivocada. El trabajo del analista es **aclarar → consultar → validar → concluir → recomendar**. Código: `analyses/tickets.py` · resultados crudos: `output/resultados.json`.

---

## T-01 · "El dashboard no cuadra con Finanzas" — Ana Gutiérrez (Controller)
**Pedido original:** *"Las ventas del dashboard dan más que el cierre de caja. ¿Cuál está mal?"*
**Aclaración (preguntas que hice antes de tocar SQL):** ¿Qué número usa Finanzas? → cierre de caja = cobrado menos devoluciones. ¿Qué muestra el dashboard? → suma de líneas con `event_type='sale'`.
**Hipótesis:** el dashboard muestra venta **bruta** (sin restar devoluciones).
```sql
SELECT sum(cierre_caja) finanzas, sum(venta_bruta_modelo) bruta, sum(venta_neta_modelo) neta
FROM analytics.mart_conciliacion_finanzas;
```
| Métrica (12 meses) | ARS |
|---|---|
| Cierre de caja (Finanzas) | 14.147,7 M |
| Dashboard viejo (bruta) | 14.436,0 M (**+2,04%**) |
| Modelo nuevo (neta) | 14.147,7 M (diferencia máx. por tienda/día: $0,07 por redondeo) |

![T01](../output/T01_conciliacion.png)
**Conclusión:** no había error de datos sino de **definición**. **Acción:** una sola métrica `venta_neta` en `fct_ventas` (documentada en `docs/metricas.md`) y un test dbt que falla si la diferencia con Finanzas supera 0,5% en cualquier tienda/día.

---

## T-02 · "¿Por qué cayeron las ventas de Salta la semana del 19/10?" — Lucía Ferreyra (Comercial)
**Aclaración:** ¿cayó toda la provincia o algunas tiendas? ¿hubo feriado/clima? → primero desagregar.
```sql
SELECT v.fecha, v.store_id, sum(venta_neta) FROM analytics.fct_ventas v JOIN analytics.dim_tienda t USING (store_id)
WHERE t.provincia = 'Salta' AND v.fecha BETWEEN '2026-10-05' AND '2026-11-01' GROUP BY 1, 2;
```
![T02](../output/T02_caida_salta.png)
**Resultado:** las otras 4 tiendas de Salta están normales; **T017 no registra ventas el 20, 21 y 22/10** (cero, no "bajo").
**Conclusión:** no es demanda, es **operativo**: un cero exacto de 3 días es una caída de sistema de cobro o un cierre. Confirmado con Operaciones (falla del servidor de cajas).
**Recomendación:** alerta automática "tienda con 0 ventas en horario comercial" (la toma el equipo de Data Engineering).
🎤 *Lección:* antes de buscar causas de negocio, descartá causas de datos/operación.

---

## T-03 · "¿Funcionó el cupón del 15% por email?" — Marketing
**Diseño:** experimento A/B del 04/05 al 14/06, socios con email asignados **al azar** a tratamiento (cupón) o control. Solo clientes dados de alta antes del inicio.
| | Control | Tratamiento |
|---|---|---|
| Clientes | 1.633 | 1.592 |
| Compras por cliente (6 semanas) | 3,15 | 3,58 |
| Diferencia | | **+13,9%** · z = 3,98 · **p = 0,00007** |

![T03](../output/T03_ab_test.png)
**Pero:** la venta por cliente del grupo tratamiento fue **menor** (venta incremental total ≈ **−15,5 M ARS**) y el descuento costó ≈ **34,1 M ARS**.
**Conclusión:** el cupón **sí cambia el comportamiento** (estadísticamente significativo) pero **no es rentable**: la gente vino más veces con canastas chicas y se llevó el 15% en compras que igual iba a hacer.
**Recomendación:** no escalar el cupón general; probar cupón con **monto mínimo** de compra o solo en categorías de alto margen (nuevo experimento).
🎤 *Lección:* "significativo" no es lo mismo que "conviene". Siempre traducir a plata.

---

## T-04 · "¿Cuánto retenemos clientes nuevos?" — Head of Data
![T04](../output/T04_cohortes.png)
**Trampa evitada:** los datos empiezan en dic-2025; si tomás "primera compra" sin filtrar, todos los clientes viejos parecen nuevos de diciembre (*censura por izquierda*). Solo se analizan clientes con alta desde dic-2025.
**Resultado:** retención mes 1 promedio ≈ **76%**; la cohorte de **mayo** retiene notablemente menos (~62-64%).
**Conclusión:** el supermercado retiene bien (compra semanal); mayo coincide con el experimento del cupón → clientes que llegaron "por el descuento" vuelven menos.
**Recomendación:** medir la retención de captados por promoción por separado antes de evaluar campañas de adquisición.

---

## T-05 · "¿Quiénes son nuestros mejores clientes?" — CRM
| Segmento RFM | % clientes | % venta |
|---|---|---|
| Campeones | 22,8% | **47,2%** |
| Leales | 22,3% | 25,9% |
| En riesgo | 14,9% | 15,8% |
| Perdidos | 25,1% | 6,4% |
| Nuevos / prometedores | 8,9% | 2,9% |
| Necesitan atención | 6,0% | 2,0% |

![T05](../output/T05_rfm.png)
**Conclusión:** 1 de cada 5 socios genera casi la mitad de la venta. "En riesgo" (15% de la venta) es la prioridad: compraban seguido y dejaron de venir.
**Recomendación:** campaña de reactivación para "En riesgo" (no para "Perdidos", donde el retorno es bajo) y beneficio exclusivo Andes Club Oro para Campeones.

---

## T-06 · "¿Qué productos ponemos juntos en góndola / combos?" — Comercial
`lift = P(A y B) / (P(A)·P(B))`: >1 = se compran juntos más de lo esperable por azar.
| Par | Lift |
|---|---|
| Dulce de leche + Leche | 2,90 |
| Fernet + Gaseosa cola | 2,66 |
| Asado + Papa | 2,63 |
| Azúcar + Yerba | 2,56 |
| Fideos + Tomate triturado | 2,12 |

![T06](../output/T06_canasta.png)
**Recomendación:** combos y exhibición cruzada (fernet junto a gaseosas, papa en la carnicería). Medir con un A/B por tiendas.

---

## T-07 · "El aumento de Bebidas, ¿nos hizo perder volumen?" — Pricing
Aumento de **+18%** el 1/9. Comparación 8 semanas antes vs. después **contra el resto de las categorías** (diferencia en diferencias), para no confundir el efecto con estacionalidad o inflación general.
| | Variación unidades |
|---|---|
| Bebidas | **−21,5%** |
| Resto | −0,4% |
| Precio relativo Bebidas | +18,6% |
| **Elasticidad estimada** | **≈ −1,14** |

![T07](../output/T07_elasticidad.png)
**Conclusión:** demanda **elástica** (|e| > 1): por cada 1% de aumento se perdió ~1,14% de unidades → la facturación de Bebidas **bajó** pese al aumento.
**Recomendación:** revisar el aumento en marcas con sustitutos (gaseosas, aguas) y mantenerlo en las de baja sustitución; validar con un test de precios por tienda.
