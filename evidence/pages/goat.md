---
title: Greatest Of All Time 🐐
sidebar_position: 2
---

# Greatest Of All Time 🐐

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
  driver.id,
  driver.first_name,
  driver.last_name,
  driver.name as driver_name,
  elo_driver.elo as max_elo,
  grand_prix.short_name as race_name,
  race.date as race_date,
  '/driver?driver=' || driver.id as driver_link,
  '/race?race=' || race.id as race_link
from driver
  join elo_driver on elo_driver.driver_id = driver.id
  join race on race.id = elo_driver.race_id
  join grand_prix on grand_prix.id = race.grand_prix_id
where elo_driver.model = {{model}}
qualify row_number() over (partition by elo_driver.driver_id order by elo_driver.elo desc) = 1
```

{% table data="goat" wrap_titles=true page_size=25 search=true subtotals=false %}
  {% dimension value="last_name" link="driver_link" /%}
  {% dimension value="first_name" /%}
  {% dimension value="race_name" link="race_link" /%}
  {% dimension value="race_date" date_grain="day" /%}
  {% measure value="max(max_elo)" title="Max Rating" fmt="num0" sort="desc" /%}
{% /table %}

# Change over Time 📈

{% dropdown
    data="goat"
    id="driver_filter"
    value_column="id"
    label_column="driver_name"
    order="max_elo desc"
    multiple=true
    search=true
    initial_value=["lewis-hamilton", "max-verstappen"]
/%}

```sql timeline
select
  race.date,
  elo_driver.elo,
  driver.name as driver_name
from driver
  join elo_driver on driver.id = elo_driver.driver_id
  join race on race.id = elo_driver.race_id
where
  driver.id in {{driver_filter}}
  and elo_driver.model = {{model}}
```

{% line_chart
    data="timeline"
    x="date"
    y="avg(elo)"
    series="driver_name"
    height=500
    line_options={step="end"}
    handle_missing="gaps"
    y_axis_options={fit_to_data=true title="Rating"}
    echarts_options={dataZoom=[{type="slider" bottom=10}] grid={bottom=50}}
/%}
