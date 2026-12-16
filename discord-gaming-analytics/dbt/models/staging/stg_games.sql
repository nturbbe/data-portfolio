{{
  config(
    materialized='view',
    description='Cleaned synthetic games. One row per game (20 games).'
  )
}}
{% if target.type == 'bigquery' %}
select
    game_id,
    game_name,
    genre,
    publisher,
    cast(release_year as int64) as release_year,
    cast(is_free_to_play as bool) as is_free_to_play,
    cast(avg_rating as float64) as avg_rating
from {{ source('raw', 'games') }}
{% else %}
select
    cast(game_id as varchar) as game_id,
    cast(game_name as varchar) as game_name,
    cast(genre as varchar) as genre,
    cast(publisher as varchar) as publisher,
    cast(release_year as integer) as release_year,
    cast(is_free_to_play as boolean) as is_free_to_play,
    cast(avg_rating as double) as avg_rating
from read_csv_auto('{{ var("raw_data_path") }}/games.csv', header=true)
{% endif %}
