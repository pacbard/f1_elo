---
title: Constructor Elo Ratings 🏁
sidebar_position: 3
---

# Constructor Elo Ratings 🏁

Car ratings are reset toward the average at the start of every season, so a constructor's peak belongs to one specific car.

```sql models
select id, name, sort from elo_model
```

{% dropdown
    data="models"
    id="model"
    value_column="id"
    label_column="name"
    order="sort"
    initial_value="elo"
    title="Rating model"
/%}

```sql goat
select
  constructor.id,
  constructor.name as constructor_name,
  elo_constructor.elo as max_elo,
  elo_constructor.year as best_season,
  grand_prix.short_name as race_name,
  race.date as race_date,
  '/team?team=' || constructor.id as constructor_link,
  '/race?race=' || race.id as race_link
from constructor
  join elo_constructor on elo_constructor.constructor_id = constructor.id
  join race on race.id = elo_constructor.race_id
  join grand_prix on grand_prix.id = race.grand_prix_id
where elo_constructor.model = {{model}}
qualify row_number() over (partition by elo_constructor.constructor_id order by elo_constructor.elo desc) = 1
```

{% table data="goat" wrap_titles=true page_size=25 search=true subtotals=false %}
  {% dimension value="constructor_name" title="Constructor" link="constructor_link" /%}
  {% dimension value="best_season" title="Season" fmt="0" /%}
  {% dimension value="race_name" link="race_link" /%}
  {% dimension value="race_date" date_grain="day" /%}
  {% measure value="max(max_elo)" title="Max Elo" fmt="num0" sort="desc" /%}
{% /table %}

# Change over Time 📈

{% dropdown
    data="goat"
    id="constructor_filter"
    value_column="id"
    label_column="constructor_name"
    order="max_elo desc"
    multiple=true
    search=true
    initial_value=["ferrari", "mercedes", "red-bull"]
/%}

```sql timeline
select
  race.date,
  elo_constructor.elo,
  constructor.name as constructor_name
from constructor
  join elo_constructor on constructor.id = elo_constructor.constructor_id
  join race on race.id = elo_constructor.race_id
where
  constructor.id in {{constructor_filter}}
  and elo_constructor.model = {{model}}
```

{% line_chart
    data="timeline"
    x="date"
    y="avg(elo)"
    series="constructor_name"
    height=500
    line_options={step="end"}
    handle_missing="gaps"
    y_axis_options={fit_to_data=true title="Elo"}
    echarts_options={dataZoom=[{type="slider" bottom=10}] grid={bottom=50}}
/%}
