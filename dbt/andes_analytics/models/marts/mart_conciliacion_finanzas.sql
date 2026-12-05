-- T-01: compara la venta del modelo contra el cierre de caja de Finanzas por tienda y día.
select f.fecha, f.store_id, f.cierre_caja,
       coalesce(v.venta_neta, 0)  as venta_neta_modelo,
       coalesce(v.venta_bruta, 0) as venta_bruta_modelo,
       round(coalesce(v.venta_neta, 0) - f.cierre_caja, 2) as diferencia
from {{ ref('stg_finance_cash_close') }} f
left join (select fecha, store_id, sum(venta_neta) venta_neta, sum(venta_bruta) venta_bruta
           from {{ ref('fct_ventas') }} group by 1, 2) v
  on v.fecha = f.fecha and v.store_id = f.store_id
