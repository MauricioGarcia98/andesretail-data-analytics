-- T-04: retención por cohorte de primera compra (mes). % de clientes de la cohorte que vuelven en el mes N.
-- ⚠️ Trampa de sesgo (censura por izquierda): los datos empiezan en dic-2025, así que la "primera compra"
-- de un cliente viejo parece ser en diciembre aunque compre hace años. Solo se incluyen clientes dados de
-- alta desde dic-2025: son los únicos cuya primera compra realmente vemos.
with primera as (
    select t.customer_id, min({{ dbt.date_trunc('month', 't.fecha') }}) as cohorte
    from {{ ref('fct_tickets') }} t join {{ ref('dim_cliente') }} c on c.customer_id = t.customer_id
    where c.fecha_alta >= date '2025-12-01' group by 1
), actividad as (
    select distinct t.customer_id, p.cohorte, {{ dbt.date_trunc('month', 't.fecha') }} as mes
    from {{ ref('fct_tickets') }} t join primera p using (customer_id)
)
select cohorte,
       {{ dbt.datediff('cohorte', 'mes', 'month') }} as mes_n,
       count(distinct customer_id) as clientes_activos,
       round(count(distinct customer_id) * 1.0 / max(count(distinct customer_id)) over (partition by cohorte), 4) as retencion
from actividad group by 1, 2
