# F1_Elo

This project calculates and tracks Elo ratings for Formula 1 drivers and teams.

## Features

*   **Two rating models:** an additive driver + car Elo and an OpenSkill (Plackett-Luce) model. Both treat each car as a driver plus a constructor-season, so the driver's skill is separated from the car. See `etl/calculate_elo.py` and the site's Information page for details.
*   **Data Management:** Stores and manages driver, team, and race data.
*   **Historical Tracking:** Tracks Elo ratings over time, providing insights into performance trends.
*   **Data Visualization**: Provides a way to visualize the data.

## Getting Started

### Prerequisites

*   Python 3.10
*   Dependencies are managed using `uv`

### Installation

1.  Clone the repository:
    ```bash
    git clone <repository_url>
    ```
2.  Install dependencies:
    ```bash
    uv sync
    ```

### Usage

1.  Run the main script:
    ```bash
    cd etl
    uv run python etl.py
    uv run python calculate_elo.py
    ```
2.  Optionally, re-tune the Elo parameters (grid search on next-race head-to-head log-loss):
    ```bash
    uv run python calculate_elo.py --tune
    ```

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues.

## License

This project is licensed under the MIT License.
