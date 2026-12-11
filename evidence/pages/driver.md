---
title: Driver
sidebar_position: 4
---

```sql drivers
select distinct driver.id, driver.name
from driver
  join elo_driver on elo_driver.driver_id = driver.id
```

{% dropdown
    data="drivers"
    id="driver"
    value_column="id"
    label_column="name"
    order="name"
    initial_value="max-verstappen"
    search=true
    title="Driver"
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

```sql driver_elo
select
  driver.name as driver_name,
  elo.year,
  elo.round,
  race.date,
  grand_prix.short_name,
  elo.elo,
  elo.elo_change,
  elo.R,
  elo.E,
  case when elo.car_failure then 'Car failure' end as note,
  '/race?race=' || race.id as race_link
from driver
  join elo_driver as elo on driver.id = elo.driver_id
  join race on race.id = elo.race_id
  join grand_prix on grand_prix.id = race.grand_prix_id
where
  driver.id = {{driver}}
  and elo.model = {{model}}
```

# Stats for {% value data="driver_elo" value="driver_name" limit=1 /%}

{% big_value data="driver_elo" value="max(elo)" title="Max Rating" fmt="num0" /%}
{% big_value data="driver_elo" value="min(elo)" title="Min Rating" fmt="num0" /%}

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

{% table data="driver_elo" subtotals=false %}
  {% dimension value="date" date_grain="day" sort="desc" /%}
  {% dimension value="short_name" title="Race" link="race_link" /%}
  {% dimension value="year" fmt="0" /%}
  {% dimension value="round" fmt="num0" /%}
  {% measure value="sum(elo)" title="Rating" fmt="num0" /%}
  {% measure value="sum(elo_change)" title="Rating Change" fmt="num1" viz="delta" /%}
  {% measure value="sum(R)" title="HtH Wins" fmt="num0" /%}
  {% measure value="sum(E)" title="HtH Expected" fmt="num1" /%}
  {% dimension value="note" title="Note" /%}
{% /table %}

# Teams

```sql teams
select distinct race_result.constructor_id, constructor.name
from race_result
  join constructor on constructor.id = race_result.constructor_id
where race_result.driver_id = {{driver}}
```

{% dropdown
    data="teams"
    id="team_filter"
    value_column="constructor_id"
    label_column="name"
    multiple=true
    placeholder="All teams"
    title="Teams"
/%}

```sql constructor_elo
select distinct
  constructor.name as constructor_name,
  race.date,
  elo.elo
from constructor
  join elo_constructor as elo on constructor.id = elo.constructor_id
  join race on race.id = elo.race_id
  join race_result on race_result.race_id = elo.race_id and race_result.constructor_id = constructor.id
where
  race_result.driver_id = {{driver}}
  and elo.model = {{model}}
  [[ and constructor.id in {{team_filter}} ]]
```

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
