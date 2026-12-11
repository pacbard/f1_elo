---
title: F1 Ratings 🏎️
sidebar_position: 1
---

# F1 Ratings 🏎️

```sql seasons
select distinct year from elo_driver order by year desc
```

{% dropdown data="seasons" id="season" value_column="year" order="year desc" select_first=true title="Season" /%}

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

```sql races
select
  race.id,
  race.round,
  race.date,
  race.official_name,
  grand_prix.short_name,
  '/race?race=' || race.id as race_link
from race
  join grand_prix on grand_prix.id = race.grand_prix_id
where
  race.year = {{season}}
  and race.round <= (select max(round) from elo_driver where year = {{season}})
```

```sql driver_standings
select
  driver.name as driver_name,
  elo.year,
  elo.round,
  race.date,
  grand_prix.short_name,
  elo.driver_id,
  elo.elo,
  elo.elo_change,
  elo.R,
  elo.E,
  '/race?race=' || race.id as race_link,
  '/driver?driver=' || driver.id as driver_link
from driver
  join elo_driver as elo on driver.id = elo.driver_id
  join race on race.id = elo.race_id
  join grand_prix on grand_prix.id = race.grand_prix_id
where
  race.year = {{season}}
  and elo.model = {{model}}
```

```sql team_standings
select
  constructor.name as constructor_name,
  elo.year,
  elo.round,
  race.date,
  grand_prix.short_name,
  elo.constructor_id,
  elo.elo,
  elo.elo_change,
  elo.R,
  elo.E,
  '/race?race=' || race.id as race_link,
  '/team?team=' || constructor.id as team_link
from constructor
  join elo_constructor as elo on constructor.id = elo.constructor_id
  join race on race.id = elo.race_id
  join grand_prix on grand_prix.id = race.grand_prix_id
where
  race.year = {{season}}
  and elo.model = {{model}}
```

## Races

{% table data="races" page_size=30 subtotals=false %}
  {% dimension value="round" fmt="num0" sort="asc" /%}
  {% dimension value="date" date_grain="day" /%}
  {% dimension value="short_name" title="Name" link="race_link" /%}
{% /table %}

## Driver Standings

{% table data="driver_standings" subtotals=true collapsible=true show_total_row=false page_size=200 %}
  {% dimension value="driver_name" title="Driver" link="driver_link" /%}
  {% dimension value="short_name" title="Race" link="race_link" /%}
  {% measure value="avg(elo)" title="Rating" fmt="num0" sort="desc" /%}
  {% measure value="sum(elo_change)" title="Rating Change" fmt="num1" viz="delta" /%}
  {% measure value="sum(R)" title="HtH Wins" fmt="num0" /%}
  {% measure value="sum(E)" title="HtH Expected" fmt="num1" /%}
{% /table %}

{% details title="Progress Chart" %}

{% line_chart
    data="driver_standings"
    x="round"
    y="avg(elo)"
    series="driver_name"
    height=500
    line_options={step="end"}
    handle_missing="gaps"
    y_axis_options={fit_to_data=true title="Rating"}
    echarts_options={dataZoom=[{type="slider" bottom=10}] grid={bottom=50}}
/%}

{% /details %}

## Constructor Standings

{% table data="team_standings" subtotals=true collapsible=true show_total_row=false page_size=200 %}
  {% dimension value="constructor_name" title="Constructor" link="team_link" /%}
  {% dimension value="short_name" title="Race" link="race_link" /%}
  {% measure value="avg(elo)" title="Rating" fmt="num0" sort="desc" /%}
  {% measure value="sum(elo_change)" title="Rating Change" fmt="num1" viz="delta" /%}
  {% measure value="sum(R)" title="HtH Wins" fmt="num0" /%}
  {% measure value="sum(E)" title="HtH Expected" fmt="num1" /%}
{% /table %}

{% details title="Progress Chart" %}

{% line_chart
    data="team_standings"
    x="round"
    y="avg(elo)"
    series="constructor_name"
    height=500
    line_options={step="end"}
    handle_missing="gaps"
    y_axis_options={fit_to_data=true title="Rating"}
    echarts_options={dataZoom=[{type="slider" bottom=10}] grid={bottom=50}}
/%}

{% /details %}
