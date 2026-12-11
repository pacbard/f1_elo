---
title: Team
sidebar_position: 5
---

```sql teams
select distinct constructor.id, constructor.name
from constructor
  join elo_constructor on elo_constructor.constructor_id = constructor.id
```

{% dropdown
    data="teams"
    id="team"
    value_column="id"
    label_column="name"
    order="name"
    initial_value="ferrari"
    search=true
    title="Constructor"
/%}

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

```sql constructor_elo
select
  constructor.name as constructor_name,
  elo.year,
  elo.round,
  race.date,
  grand_prix.short_name,
  elo.elo,
  elo.elo_change,
  elo.R,
  elo.E,
  '/race?race=' || race.id as race_link
from constructor
  join elo_constructor as elo on constructor.id = elo.constructor_id
  join race on race.id = elo.race_id
  join grand_prix on grand_prix.id = race.grand_prix_id
where
  constructor.id = {{team}}
  and elo.model = {{model}}
```

# Stats for {% value data="constructor_elo" value="constructor_name" limit=1 /%}

{% big_value data="constructor_elo" value="max(elo)" title="Max Rating" fmt="num0" /%}
{% big_value data="constructor_elo" value="min(elo)" title="Min Rating" fmt="num0" /%}

{% line_chart
    data="constructor_elo"
    x="date"
    y="avg(elo)"
    series="constructor_name"
    height=500
    line_options={step="end"}
    handle_missing="gaps"
    y_axis_options={fit_to_data=true title="Rating"}
    echarts_options={dataZoom=[{type="slider" bottom=10}] grid={bottom=50}}
/%}

{% table data="constructor_elo" subtotals=false %}
  {% dimension value="date" date_grain="day" sort="desc" /%}
  {% dimension value="short_name" title="Race" link="race_link" /%}
  {% dimension value="year" fmt="0" /%}
  {% dimension value="round" fmt="num0" /%}
  {% measure value="sum(R)" title="HtH Result" fmt="num0" /%}
  {% measure value="sum(E)" title="HtH Expectation" fmt="num1" /%}
  {% measure value="sum(elo)" title="Rating" fmt="num0" /%}
  {% measure value="sum(elo_change)" title="Rating Change" fmt="num1" viz="delta" /%}
{% /table %}

# Drivers

```sql drivers
select distinct race_result.driver_id, driver.name
from race_result
  join driver on driver.id = race_result.driver_id
where race_result.constructor_id = {{team}}
```

{% dropdown
    data="drivers"
    id="driver_filter"
    value_column="driver_id"
    label_column="name"
    multiple=true
    search=true
    placeholder="All drivers"
    title="Drivers"
/%}

```sql driver_elo
select distinct
  driver.name as driver_name,
  race.date,
  elo.elo
from driver
  join elo_driver as elo on driver.id = elo.driver_id
  join race on race.id = elo.race_id
  join race_result on race_result.race_id = elo.race_id and race_result.driver_id = driver.id
where
  race_result.constructor_id = {{team}}
  and elo.model = {{model}}
  [[ and driver.id in {{driver_filter}} ]]
```

{% line_chart
    data="driver_elo"
    x="date"
    y="avg(elo)"
    series="driver_name"
    height=500
    line_options={step="end"}
    handle_missing="gaps"
    y_axis_options={fit_to_data=true title="Rating"}
    echarts_options={dataZoom=[{type="slider" bottom=10}] grid={bottom=50}}
/%}
