-- T-05: segmentación RFM (Recencia, Frecuencia, Monto) en quintiles. 5 = mejor.
with base as (
    select customer_id,
           {{ dbt.datediff('max(fecha)', "date '2026-11-30'", 'day') }} as recencia_dias,
           count(*)          as frecuencia,
           sum(venta_neta)   as monto
    from {{ ref('fct_tickets') }} where customer_id is not null group by 1
), score as (
    select *, 6 - ntile(5) over (order by recencia_dias) as r,
              ntile(5) over (order by frecuencia) as f,
              ntile(5) over (order by monto) as m
    from base
)
select *,
  case when r >= 4 and f >= 4 and m >= 4 then 'Campeones'
       when r >= 3 and f >= 3              then 'Leales'
       when r >= 4 and f <= 2              then 'Nuevos / prometedores'
       when r <= 2 and f >= 3              then 'En riesgo'
       when r <= 2 and f <= 2              then 'Perdidos'
       else 'Necesitan atención' end as segmento_rfm
from score
