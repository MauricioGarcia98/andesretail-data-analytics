select store_id, nombre, provincia, ciudad, formato from {{ raw('stores') }}
