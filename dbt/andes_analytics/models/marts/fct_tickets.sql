-- Grano: ticket. Para ticket promedio y frecuencia de compra.
select ticket_id, fecha, store_id, customer_id,
       count(*) as lineas, sum(qty) as unidades, sum(venta_neta) as venta_neta,
       max(case when discount_pct = 0.15 then 1 else 0 end) as uso_cupon_ab
from {{ ref('fct_ventas') }}
where event_type = 'sale'
group by 1, 2, 3, 4
