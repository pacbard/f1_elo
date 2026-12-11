"""Rate F1 drivers and cars with two models and write the results to DuckDB.

Both models treat each car in a race as a two-member team: the driver plus the
constructor-season ("car"). Teammates share the car, so their head-to-head is
pure driver signal; gaps between teams are split between driver and car.

* ``elo``       – additive pairwise Elo. Expected score uses driver + car; one
                  shared residual updates the driver (K_DRIVER) and the car
                  (K_CAR). Car ratings regress toward the mean every season.
* ``openskill`` – Weng-Lin Plackett-Luce rating of the full finishing order.
                  Credit is split by each member's uncertainty (sigma), so a
                  new car-season absorbs most of the early-season signal.

Entries are filtered and classified before rating:

* non-starters (DNQ, DNPQ, DNS, DNP), shared cars and the Indianapolis 500 are
  dropped;
* retirements caused by the car (engine, gearbox, technical DSQ, ...) only
  affect car ratings; the driver's rating is left untouched;
* retirements caused by the driver (accident, spin, ...) count as a normal
  result, ordered by laps completed;
* retirements for illness, injury or withdrawal are dropped.

Run ``python calculate_elo.py --tune`` to grid-search the Elo parameters on
next-race pairwise log-loss.
"""

import argparse
import csv
import itertools
import math
import os
import re
import sys
import tempfile
from collections import defaultdict

import duckdb
from openskill.models import PlackettLuce

DB_PATH = "f1db_local.duckdb"

# --- Elo parameters (picked with --tune) -------------------------------------
BASE = 1000.0
K_DRIVER = 32.0
K_CAR = 96.0
CAR_CARRY = 0.85  # share of last season's car rating (relative to BASE) kept
DRIVER_CARRY = 0.9  # share of the driver rating kept over the winter

# --- OpenSkill parameters ----------------------------------------------------
OS_CAR_CARRY = 0.95  # share of last season's car mu (relative to default) kept
OS_CAR_SIGMA_RESET = 0.9  # car sigma is raised to at least this * default
OS_DRIVER_SIGMA_WINTER = 0.5  # sigma added to every driver between seasons
OS_TAU = 0.25  # sigma added to every rating before each race
# Head-to-head win probability is logistic((mu_i - mu_j) / OS_PAIR_SCALE), with
# mu summed over driver + car. The scale is fitted on next-race head-to-heads
# (the run prints the current best fit). Ratings are shown on the Elo scale,
# 1000 + OS_ELO_POINTS * (mu - 25), so a gap means the same win probability as
# in the Elo model.
OS_PAIR_SCALE = 25.0
OS_ELO_POINTS = 400 / (math.log(10) * OS_PAIR_SCALE)

NON_STARTER = {"DNQ", "DNPQ", "DNS", "DNP"}
DRIVER_FAULT = re.compile(
    r"accident|collision|spun|spin\b|ignored|illegal start|formation lap|"
    r"push start|outside assistance|rejoined|driving too slowly|"
    r"failed to serve|reversed in pits|misled stewards",
    re.IGNORECASE,
)
NOT_RACED = re.compile(
    r"in practice|in qualifying|in warm-up|in support race|physical|injury|"
    r"unwell|illness|unfit|withdrew|practice only|reserve driver|car raced by|"
    r"money dispute|safety concerns|tyre dispute|car seized|camera car",
    re.IGNORECASE,
)


def classify(position_number, position_text, reason):
    """Return 'ok', 'car' (car-caused retirement) or None (drop the entry)."""
    if position_text in NON_STARTER:
        return None
    if position_number is not None:
        return "ok"
    reason = reason or ""
    if NOT_RACED.search(reason):
        return None
    if DRIVER_FAULT.search(reason):
        return "ok"
    # Mechanical failures, technical DSQs and unknown reasons: blame the car.
    return "car"


def load_races(conn):
    rows = conn.execute(
        """
        select
            race.year, race.round, rr.race_id, rr.driver_id, rr.constructor_id,
            rr.position_display_order, rr.position_number, rr.position_text,
            rr.reason_retired
        from race_result as rr
            join race on race.id = rr.race_id
        where rr.shared_car = 0
          and race.grand_prix_id <> 'indianapolis'
        order by race.year, race.round, rr.position_display_order
        """
    ).fetchall()

    races = []
    for (year, rnd, race_id), group in itertools.groupby(rows, key=lambda r: r[:3]):
        entries = []
        seen = set()
        for _, _, _, driver, constructor, order, pos, text, reason in group:
            status = classify(pos, text, reason)
            if status is None or driver in seen:
                continue
            seen.add(driver)
            entries.append(
                {"driver": driver, "car": constructor, "order": order, "status": status}
            )
        if len(entries) > 1:
            races.append({"year": year, "round": rnd, "race_id": race_id, "entries": entries})
    return races


def score(a, b):
    if a["order"] < b["order"]:
        return 1.0
    if a["order"] > b["order"]:
        return 0.0
    return 0.5


# --- Additive Elo -------------------------------------------------------------
def run_elo(races, k_driver=K_DRIVER, k_car=K_CAR, car_carry=CAR_CARRY,
            driver_carry=DRIVER_CARRY, eval_from=None):
    """Return (driver_rows, car_rows, log_loss)."""
    driver = {}
    car = {}
    driver_season = {}
    car_season = {}
    driver_rows, car_rows = [], []
    loss, n_loss = 0.0, 0

    for race in races:
        year, entries = race["year"], race["entries"]

        # Season boundaries: regress toward the mean.
        for e in entries:
            d, c = e["driver"], e["car"]
            if d in driver and driver_season[d] != year:
                driver[d] = BASE + driver_carry * (driver[d] - BASE)
            if c in car and car_season[c] != year:
                car[c] = BASE + car_carry * (car[c] - BASE)
            driver.setdefault(d, BASE)
            car.setdefault(c, BASE)
            driver_season[d] = year
            car_season[c] = year

        strength = [driver[e["driver"]] + car[e["car"]] for e in entries]
        n = len(entries)
        d_res = [0.0] * n
        d_cnt = [0] * n
        c_res = [0.0] * n
        r_sum = [0.0] * n
        e_sum = [0.0] * n
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                exp = 1.0 / (1.0 + 10 ** ((strength[j] - strength[i]) / 400.0))
                res = score(entries[i], entries[j])
                r_sum[i] += res
                e_sum[i] += exp
                c_res[i] += res - exp
                if entries[i]["status"] == "ok" and entries[j]["status"] == "ok":
                    d_res[i] += res - exp
                    d_cnt[i] += 1
                    if eval_from is not None and year >= eval_from and i < j:
                        p = min(max(exp, 1e-9), 1 - 1e-9)
                        loss -= res * math.log(p) + (1 - res) * math.log(1 - p)
                        n_loss += 1

        # Car change: mean of its entries' residuals over all opponents.
        car_delta = defaultdict(list)
        for i, e in enumerate(entries):
            car_delta[e["car"]].append(c_res[i] / (n - 1))

        for i, e in enumerate(entries):
            delta = k_driver * d_res[i] / d_cnt[i] if d_cnt[i] else 0.0
            driver[e["driver"]] += delta
            driver_rows.append((
                "elo", e["driver"], race["race_id"], year, race["round"],
                delta, driver[e["driver"]], r_sum[i], e_sum[i], None, None,
                e["status"] == "car",
            ))

        for c, deltas in car_delta.items():
            idx = [i for i, e in enumerate(entries) if e["car"] == c]
            delta = k_car * sum(deltas) / len(deltas)
            car[c] += delta
            car_rows.append((
                "elo", c, race["race_id"], year, race["round"], delta, car[c],
                sum(r_sum[i] for i in idx) / len(idx),
                sum(e_sum[i] for i in idx) / len(idx), None, None,
            ))

    return driver_rows, car_rows, (loss / n_loss if n_loss else None)


# --- OpenSkill (Plackett-Luce) ------------------------------------------------
def openskill_model(tau=OS_TAU):
    # gamma=1 instead of the default sigma/c: with ~20 teams per race the
    # default barely shrinks sigma, so ratings never settle.
    return PlackettLuce(
        tau=tau, gamma=lambda c, k, mu, sigma_sq, team, rank, weights: 1.0
    )


def win_prob(diff, scale=OS_PAIR_SCALE):
    return 1.0 / (1.0 + math.exp(-diff / scale))


def fit_pair_scale(pairs):
    """Best logistic scale for (mu difference, outcome) pairs, by grid search."""
    def loss(scale):
        total = 0.0
        for diff, res in pairs:
            p = min(max(win_prob(diff, scale), 1e-9), 1 - 1e-9)
            total -= res * math.log(p) + (1 - res) * math.log(1 - p)
        return total / len(pairs)

    return min((loss(s / 2), s / 2) for s in range(4, 61))


def run_openskill(races, car_carry=OS_CAR_CARRY, car_sigma_reset=OS_CAR_SIGMA_RESET,
                  driver_winter=OS_DRIVER_SIGMA_WINTER, tau=OS_TAU, eval_from=None):
    """Return (driver_rows, car_rows, (log_loss, fitted_pair_scale))."""
    model = openskill_model(tau)
    mu0, sigma0 = model.mu, model.sigma
    driver = {}
    car = {}
    driver_season = {}
    car_season = {}
    driver_rows, car_rows = [], []

    pairs = []

    def display(mu):
        return BASE + OS_ELO_POINTS * (mu - mu0)

    for race in races:
        year, entries = race["year"], race["entries"]

        for e in entries:
            d, c = e["driver"], e["car"]
            if d in driver and driver_season[d] != year:
                r = driver[d]
                driver[d] = model.rating(
                    mu=r.mu, sigma=min(sigma0, math.hypot(r.sigma, driver_winter))
                )
            if c in car and car_season[c] != year:
                r = car[c]
                car[c] = model.rating(
                    mu=mu0 + car_carry * (r.mu - mu0),
                    sigma=max(r.sigma, car_sigma_reset * sigma0),
                )
            driver.setdefault(d, model.rating())
            car.setdefault(c, model.rating())
            driver_season[d] = year
            car_season[c] = year

        # Expected head-to-head wins against the field, before the race.
        mus = [driver[e["driver"]].mu + car[e["car"]].mu for e in entries]
        n = len(entries)
        r_sum = [0.0] * n
        e_sum = [0.0] * n
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                res = score(entries[i], entries[j])
                e_sum[i] += win_prob(mus[i] - mus[j])
                r_sum[i] += res
                if (eval_from is not None and year >= eval_from and i < j
                        and entries[i]["status"] == "ok" and entries[j]["status"] == "ok"):
                    pairs.append((mus[i] - mus[j], res))

        def rate(subset):
            teams = [[driver[e["driver"]], car[e["car"]]] for e in subset]
            return model.rate(teams, ranks=[e["order"] for e in subset])

        # Cars learn from every finishing position, drivers only from entries
        # where the car did not fail.
        new_all = rate(entries)
        ok = [e for e in entries if e["status"] == "ok"]
        new_ok = rate(ok) if len(ok) > 1 else []
        new_driver = {e["driver"]: t[0] for e, t in zip(ok, new_ok)}

        new_car = defaultdict(list)
        for e, t in zip(entries, new_all):
            new_car[e["car"]].append(t[1])

        for i, e in enumerate(entries):
            d = e["driver"]
            old = driver[d]
            new = new_driver.get(d, old)
            driver[d] = model.rating(mu=new.mu, sigma=new.sigma)
            driver_rows.append((
                "openskill", d, race["race_id"], year, race["round"],
                display(new.mu) - display(old.mu), display(new.mu),
                r_sum[i], e_sum[i], new.mu, new.sigma, e["status"] == "car",
            ))

        for c, ratings in new_car.items():
            idx = [i for i, e in enumerate(entries) if e["car"] == c]
            old = car[c]
            mu = sum(r.mu for r in ratings) / len(ratings)
            sigma = sum(r.sigma for r in ratings) / len(ratings)
            car[c] = model.rating(mu=mu, sigma=sigma)
            car_rows.append((
                "openskill", c, race["race_id"], year, race["round"],
                display(mu) - display(old.mu), display(mu),
                sum(r_sum[i] for i in idx) / len(idx),
                sum(e_sum[i] for i in idx) / len(idx), mu, sigma,
            ))

    fit = fit_pair_scale(pairs) if pairs else (None, None)
    return driver_rows, car_rows, fit


# --- Output -------------------------------------------------------------------
def write(conn, driver_rows, car_rows):
    conn.execute("drop view if exists elo_calc")
    conn.execute(
        """
        create or replace table elo_driver (
            model varchar, driver_id varchar, race_id integer, year integer,
            round integer, elo_change double, elo double, R double, E double,
            mu double, sigma double, car_failure boolean
        )
        """
    )
    conn.execute(
        """
        create or replace table elo_constructor (
            model varchar, constructor_id varchar, race_id integer, year integer,
            round integer, elo_change double, elo double, R double, E double,
            mu double, sigma double
        )
        """
    )
    with tempfile.TemporaryDirectory() as tmp:
        for table, rows in (("elo_driver", driver_rows), ("elo_constructor", car_rows)):
            path = os.path.join(tmp, f"{table}.csv")
            with open(path, "w", newline="") as f:
                csv.writer(f).writerows(rows)
            conn.execute(
                f"insert into {table} select * from read_csv(?, header=false, all_varchar=true)",
                [path],
            )
    conn.execute(
        """
        create or replace table elo_model as
        select * from (values
            ('elo', 'Elo (driver + car)', 1),
            ('openskill', 'OpenSkill (Plackett-Luce)', 2)
        ) as t(id, name, sort)
        """
    )


def tune(races):
    grid = itertools.product(
        [16, 32, 48, 64],  # k_driver
        [64, 96, 128],  # k_car
        [0.5, 0.7, 0.85],  # car_carry
        [1.0, 0.9, 0.8],  # driver_carry
    )
    results = []
    for kd, kc, cc, dc in grid:
        _, _, ll = run_elo(races, kd, kc, cc, dc, eval_from=1980)
        results.append((ll, kd, kc, cc, dc))
        print(f"k_driver={kd:>3} k_car={kc:>3} car_carry={cc} driver_carry={dc}  log-loss={ll:.5f}")
    results.sort()
    print("\nBest:", results[:5])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--db", default=DB_PATH)
    parser.add_argument("--tune", action="store_true", help="grid-search Elo parameters")
    args = parser.parse_args()

    conn = duckdb.connect(args.db)
    races = load_races(conn)
    print(f"Loaded {len(races)} races")

    if args.tune:
        tune(races)
        return

    elo_d, elo_c, ll = run_elo(races, eval_from=1980)
    print(f"Elo next-race pairwise log-loss since 1980: {ll:.5f}")
    os_d, os_c, (os_ll, os_scale) = run_openskill(races, eval_from=1980)
    print(f"OpenSkill next-race pairwise log-loss since 1980: {os_ll:.5f} "
          f"(fitted OS_PAIR_SCALE={os_scale}, configured {OS_PAIR_SCALE})")
    write(conn, elo_d + os_d, elo_c + os_c)
    print(f"Wrote {len(elo_d) + len(os_d)} driver rows and {len(elo_c) + len(os_c)} car rows")
    conn.close()


if __name__ == "__main__":
    sys.exit(main())
