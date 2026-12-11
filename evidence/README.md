# F1 Ratings – Evidence site

Built with a patched [Evidence](https://github.com/evidence-dev/evidence) CLI: upstream `main`
plus the `duckdb-connection` and `static-export` branches from
[ebardelli/evidence](https://github.com/ebardelli/evidence). See `.github/workflows/build.yml`.

- `connection.yaml` points the native DuckDB connector at `../etl/f1db_local.duckdb`
  (built by `etl/etl.py` and `etl/calculate_elo.py`).
- `evidence dev` runs the site locally.
- `evidence validate` checks page syntax and SQL.
- `evidence export --output-dir build --base /f1_elo` writes the static site
  (HTML + Parquet, queried in the browser with DuckDB-WASM).

Driver, team and race pages are driven by a dropdown that syncs to the URL,
e.g. `/driver?driver=lewis-hamilton`, `/team?team=ferrari`, `/race?race=1100`.
