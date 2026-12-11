---
title: Race
sidebar_position: 6
---

```sql races
select
  race.id,
  race.year || ' ' || grand_prix.short_name as label,
  race.date
from race
  join grand_prix on grand_prix.id = race.grand_prix_id
where race.id in (select race_id from elo_driver)
```

{% dropdown
    data="races"
    id="race"
    value_column="id"
    label_column="label"
    order="date desc"
    select_first=true
    search=true
    title="Race"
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

```sql race_driver
select
  driver.name,
  elo_driver.elo,
  elo_driver.elo_change,
  elo_driver.R as position,
  elo_driver.E as expected,
  case when elo_driver.car_failure then 'Car failure' end as note,
  '/driver?driver=' || driver.id as driver_link
from elo_driver
  join driver on driver.id = elo_driver.driver_id
where elo_driver.race_id = {{race}}
  and elo_driver.model = {{model}}
```

```sql race_constructor
select
  constructor.name,
  elo_constructor.elo,
  elo_constructor.elo_change,
  elo_constructor.R as position,
  elo_constructor.E as expected,
  '/team?team=' || constructor.id as constructor_link
from elo_constructor
  join constructor on constructor.id = elo_constructor.constructor_id
where elo_constructor.race_id = {{race}}
  and elo_constructor.model = {{model}}
```

# Race Results for the {% value data="races" value="label" limit=1 where="id = {{race}}" /%}

## Driver Results

{% table data="race_driver" page_size=50 subtotals=false %}
  {% dimension value="name" title="Driver" link="driver_link" /%}
  {% measure value="sum(elo_change)" title="Rating Change" fmt="num1" viz="delta" /%}
  {% measure value="sum(elo)" title="Rating" fmt="num0" /%}
  {% measure value="sum(position)" title="HtH Wins" fmt="num0" sort="desc" /%}
  {% measure value="sum(expected)" title="HtH Expected" fmt="num1" /%}
  {% dimension value="note" title="Note" /%}
{% /table %}

## Constructor Results

{% table data="race_constructor" page_size=50 subtotals=false %}
  {% dimension value="name" title="Constructor" link="constructor_link" /%}
  {% measure value="sum(elo_change)" title="Rating Change" fmt="num1" viz="delta" /%}
  {% measure value="sum(elo)" title="Rating" fmt="num0" /%}
  {% measure value="sum(position)" title="HtH Wins" fmt="num1" sort="desc" /%}
  {% measure value="sum(expected)" title="HtH Expected" fmt="num1" /%}
{% /table %}
