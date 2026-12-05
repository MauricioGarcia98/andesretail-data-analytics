-- Grano: línea de ticket. Acá se definen UNA vez los importes (la fuente de verdad de "venta").
select
    ticket_id, line_no, cast(sale_date as date) as fecha, store_id, customer_id, sku, event_type,
    qty, unit_price, discount_pct,
    round(qty * unit_price, 2)                                   as importe_lista,
    round(qty * unit_price * discount_pct, 2)                    as descuento,
    round(qty * unit_price * (1 - discount_pct), 2)              as importe_neto   -- negativo si es devolución
from {{ raw('sales_lines') }}
