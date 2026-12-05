-- Hecho central de la estrella. Grano: línea de ticket.
-- Definiciones de negocio (acordadas con Finanzas, ver docs/metricas.md):
--   venta_bruta  = ventas sin devoluciones, después de descuentos
--   devoluciones = importe devuelto (positivo)
--   venta_neta   = venta_bruta - devoluciones   ← la que reporta Finanzas
select
    s.*,
    case when s.event_type = 'sale'   then s.importe_neto else 0 end  as venta_bruta,
    case when s.event_type = 'return' then -s.importe_neto else 0 end as devoluciones,
    s.importe_neto                                                    as venta_neta,
    round(s.qty * p.costo, 2)                                         as costo,
    round(s.importe_neto - s.qty * p.costo, 2)                        as margen
from {{ ref('stg_sales_lines') }} s
left join {{ ref('stg_products') }} p using (sku)
