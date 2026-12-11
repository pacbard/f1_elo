---
title: Information
sidebar_position: 7
---

# Information

Inspired by this [YouTube Video](https://www.youtube.com/watch?v=U16a8tdrbII), I calculate ratings for all F1 drivers and constructors using two models: [Elo](https://en.wikipedia.org/wiki/Elo_rating_system) and [OpenSkill](https://openskill.me).

## Rating Model

Every Grand Prix is scored like a round-robin chess tournament: each car is compared with every other car in the race. A finishing order of 20 cars produces 190 head-to-head results.

### Driver + car

A result is driven by two things: the driver and the car. Each car on the grid is a two-member team.

*   **Driver.** One rating for the whole career.
*   **Car.** One rating per constructor and season (the 2023 Red Bull is not the 2019 Red Bull). At the start of each season the car rating is pulled back toward the average.

Teammates share a car, so their head-to-head measures only the drivers. Gaps between teams are split between driver and car. Over a career, a driver who keeps beating teammates and doing well in several different cars builds a rating that the car can't explain.

### Which results count

*   **Non-starters** (DNQ, DNPQ, DNS) are left out, as are the Indianapolis 500 and shared cars.
*   **Car failures** (engine, gearbox, technical disqualification, ...) update the car's rating only. The driver's rating doesn't move.
*   **Driver retirements** (accident, collision, spin, ...) count as a normal result, ordered by laps completed.
*   **Illness, injury and withdrawals** are left out.

## Two Models

Use the **Rating model** selector on any page to switch between the two models.

### Elo (driver + car)

*   The expected head-to-head score uses the **sum** of driver and car ratings: `E = 1 / (1 + 10^((S_opponent − S_driver) / 400))`.
*   After each race, the average `actual − expected` across all opponents updates both members of the team, with **K = 32 for the driver** and **K = 96 for the car**. Cars move fast; driver skill moves slowly.
*   Between seasons, car ratings keep 85% of their distance from 1000, and driver ratings keep 90%.
*   Head-to-heads involving a failed car update the cars only.

These parameters minimise the log-loss of next-race head-to-head predictions since 1980.

### OpenSkill (Plackett-Luce)

*   The [OpenSkill](https://openskill.me) Plackett-Luce model rates the whole finishing order at once. Each rating has a mean (μ) and an uncertainty (σ).
*   Credit is split by uncertainty: whoever is less certain moves more. A new car-season starts with a high σ, so early-season results mostly rate the car. A veteran driver's rating is well established and moves less.
*   Car μ is reset partway toward the average every season, and car σ is raised again.
*   Ratings are shown on the Elo scale (1000 + a fitted multiple of μ − 25), so a rating gap has the same meaning in both models.

OpenSkill predicts the next race slightly worse than the tuned Elo (pairwise log-loss 0.562 vs 0.543 since 1980). It is still a useful second opinion: it rates finishing orders natively and shows how certain each rating is.

### Columns

*   **HtH Wins**: number of cars beaten in the race.
*   **HtH Expected**: number of cars the model expected the entry to beat before the race.

## Project Details

### Data Source:

The data for this project is sourced from [F1DB](https://github.com/f1db/f1db), an open database of Formula 1 history including race results, retirement reasons, drivers and constructors.
