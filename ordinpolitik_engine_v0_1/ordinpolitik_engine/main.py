from simulation.engine import SimulationEngine
from simulation.loader import load_country


def main():
    country = load_country("data/country.json")
    engine = SimulationEngine(country)

    # Run 10 years by default.
    engine.run(months=120)

    print("\nSimulation complete.")
    print("Monthly history log saved to: logs/history_log.txt")


if __name__ == "__main__":
    main()
