select customer_id, cast(fecha_alta as date) fecha_alta, provincia, segmento_club, home_store, ab_group
from {{ raw('customers') }}
