import random
from pathlib import Path
from typing import List

from simulation.models import Country, Party, IDEOLOGIES


MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]


class SimulationEngine:
    def __init__(self, country: Country):
        self.country = country
        self.history: List[str] = []

    def run(self, months: int):
        Path("logs").mkdir(exist_ok=True)

        for _ in range(months):
            entry = self.simulate_month()
            self.history.append(entry)
            print(entry)

        Path("logs/history_log.txt").write_text("\n\n".join(self.history), encoding="utf-8")

    def simulate_month(self) -> str:
        c = self.country
        headlines = []

        tax_income = self.update_economy()
        trade_income = self.update_foreign_trade()
        food_status = self.update_food()
        self.update_population_groups()
        self.update_prisons()
        self.update_parties()
        self.update_elite_politics(headlines)
        self.update_regime_stability(headlines)
        self.generate_press(headlines, tax_income, trade_income, food_status)

        ideology_report = c.total_ideology_support()
        dominant = c.dominant_public_ideology()

        month_name = MONTH_NAMES[c.month - 1]

        report = []
        report.append("=" * 72)
        report.append(f"{month_name} {c.year} | {c.name}")
        report.append("=" * 72)
        report.append(f"Government: {c.government_type} under {c.ruler_name}")
        report.append(f"Treasury: {c.treasury:.1f} | Stability: {c.stability:.1f} | Legitimacy: {c.legitimacy:.1f}")
        report.append(f"Food: {c.food_supply:.1f} | Press Freedom: {c.press_freedom:.1f} | Censorship: {c.censorship:.1f}")
        report.append(f"Average Happiness: {c.average_happiness():.1f} | Average Radicalism: {c.average_radicalism():.1f}")
        report.append(f"Dominant public ideology: {dominant}")
        report.append("")
        report.append("Public Ideology Support:")
        for ideology in IDEOLOGIES:
            report.append(f"- {ideology}: {ideology_report[ideology]:.1f}%")

        report.append("")
        report.append("Political Parties:")
        for party in sorted(c.parties, key=lambda p: p.support, reverse=True):
            report.append(f"- {party.name}: {party.support:.1f}% | {party.ideology} | {party.legality}")

        if c.prisons:
            report.append("")
            report.append(
                f"Prisons: {c.prisons.total_prisoners()} prisoners "
                f"({c.prisons.political_prisoners} political) | "
                f"Overcrowding: {c.prisons.overcrowding():.1f}%"
            )

        report.append("")
        report.append("Newspaper:")
        for headline in headlines[:8]:
            report.append(f"- {headline}")

        c.advance_month()
        return "\n".join(report)

    def update_economy(self) -> float:
        c = self.country
        income = sum(group.tax_contribution() for group in c.population_groups)

        corruption_loss = income * (c.corruption / 100) * 0.25
        repression_cost = c.repression * 0.08
        prison_cost = 0

        if c.prisons:
            prison_cost = c.prisons.total_prisoners() * 0.0006

        net_income = income - corruption_loss - repression_cost - prison_cost
        c.treasury += net_income

        # Industrialization slowly increases, but instability damages growth.
        if c.stability > 55:
            c.industrialization += 0.08
        else:
            c.industrialization -= 0.03

        c.industrialization = max(0, min(100, c.industrialization))
        return net_income

    def update_foreign_trade(self) -> float:
        c = self.country
        trade_income = sum(country.monthly_trade_income() for country in c.foreign_countries)
        c.treasury += trade_income

        # Bad legitimacy slightly hurts foreign relations.
        for foreign in c.foreign_countries:
            if c.legitimacy < 40:
                foreign.relation -= 0.05
            elif c.stability > 70:
                foreign.relation += 0.03

            foreign.relation = max(-100, min(100, foreign.relation))

        return trade_income

    def update_food(self) -> str:
        c = self.country

        peasant_output = 0
        total_demand = 0

        for group in c.population_groups:
            total_demand += group.food_demand()
            if group.name.lower() in ["peasants", "farmers", "rural workers"]:
                peasant_output += group.size * group.productivity * 0.000025

        # Industrial society imports some food through treasury.
        imports = min(c.treasury * 0.01, 5)
        c.food_supply += peasant_output + imports - total_demand

        if c.food_supply > 130:
            c.food_supply = 130
            return "Food reserves are strong."

        if c.food_supply < 50:
            c.stability -= 1.5
            c.legitimacy -= 1.2
            return "Food shortages are spreading."

        return "Food supply remains manageable."

    def update_population_groups(self):
        c = self.country
        economic_health = min(100, max(0, c.treasury / 2))

        for group in c.population_groups:
            group.update_mood(
                food_pressure=c.food_supply,
                repression=c.repression,
                economic_health=economic_health,
            )
            group.update_ideology(
                press_freedom=c.press_freedom,
                censorship=c.censorship,
                industrialization=c.industrialization,
                stability=c.stability,
            )

    def update_prisons(self):
        c = self.country
        if not c.prisons:
            return

        unrest = c.average_radicalism()
        c.prisons.monthly_update(repression=c.repression, unrest=unrest)

        overcrowding = c.prisons.overcrowding()
        if overcrowding > 20:
            c.stability -= 0.25
            c.legitimacy -= 0.18

        if c.prisons.brutality > 70 and c.press_freedom > 45:
            c.legitimacy -= 0.25

    def update_parties(self):
        c = self.country
        ideology_support = c.total_ideology_support()

        existing_ideologies = {party.ideology for party in c.parties}

        party_names = {
            "Liberalism": "Constitutional Reform League",
            "Socialism": "Workers' Social Congress",
            "Communism": "People's Revolutionary Party",
            "Nationalism": "National Renewal Bloc",
            "Ultranationalism": "Iron Homeland Front",
            "Conservatism": "Royal Conservative Union",
            "Monarchism": "Crown Loyalty League",
        }

        # Create new parties when public support is high enough.
        for ideology, support in ideology_support.items():
            if support > 13 and ideology not in existing_ideologies:
                militancy = 20
                if ideology in ["Communism", "Ultranationalism"]:
                    militancy = 45
                c.parties.append(
                    Party(
                        name=party_names.get(ideology, f"{ideology} Party"),
                        ideology=ideology,
                        support=support * 0.35,
                        militancy=militancy,
                    )
                )
                existing_ideologies.add(ideology)

        # Update support of existing parties.
        for party in c.parties:
            public_support = ideology_support.get(party.ideology, 0)
            party.support = (party.support * 0.85) + (public_support * 0.15)

            if party.ideology in ["Communism", "Ultranationalism"] and c.stability < 50:
                party.militancy += 0.25

            if c.repression > 60 and party.ideology != c.government_ideology:
                party.militancy += 0.15

            party.militancy = max(0, min(100, party.militancy))

        banned = []
        if c.censorship > 80 and c.repression > 65:
            banned = [p.ideology for p in c.parties if p.ideology != c.government_ideology]

        for party in c.parties:
            party.update_legality(banned)

    def update_elite_politics(self, headlines: List[str]):
        c = self.country

        for character in c.characters:
            if not character.alive:
                continue

            # Loyal characters strengthen legitimacy slightly.
            if character.ideology == c.government_ideology and character.loyalty > 65:
                c.legitimacy += 0.03

            # Ambitious disloyal characters can create crisis rumors.
            if character.is_likely_conspirator(c.government_ideology, c.stability):
                c.stability -= 0.25
                headline = (
                    f"Rumors spread that {character.name}, the {character.role}, "
                    f"is building a faction against the court."
                )
                headlines.append(headline)

            # Corrupt officials damage legitimacy if free press exists.
            if character.corruption > 70 and c.press_freedom > 50 and random.random() < 0.05:
                c.legitimacy -= 1.5
                headlines.append(f"Investigative journalists accuse {character.name} of corruption.")

        c.legitimacy = max(0, min(100, c.legitimacy))
        c.stability = max(0, min(100, c.stability))

    def update_regime_stability(self, headlines: List[str]):
        c = self.country
        happiness = c.average_happiness()
        radicalism = c.average_radicalism()

        if happiness < 45:
            c.stability -= 0.6
            c.legitimacy -= 0.4
            headlines.append("Public frustration grows as living conditions worsen.")

        if radicalism > 55:
            c.stability -= 0.8
            headlines.append("Radical clubs and secret circles expand across the country.")

        if c.repression > 70:
            c.stability += 0.25
            c.legitimacy -= 0.45
            headlines.append("The security apparatus expands its campaign against dissent.")

        if c.press_freedom > 65:
            c.legitimacy += 0.1
            if random.random() < 0.12:
                c.legitimacy -= 0.8
                headlines.append("A free newspaper publishes a damaging investigation into royal officials.")

        # Crisis state: parties may challenge government.
        strongest_party = max(c.parties, key=lambda p: p.support, default=None)
        if strongest_party and strongest_party.support > 35 and c.legitimacy < 45:
            if strongest_party.ideology in ["Communism", "Ultranationalism"] and strongest_party.militancy > 55:
                headlines.append(f"{strongest_party.name} calls for direct struggle against the regime.")
                c.stability -= 1.2
            elif strongest_party.ideology == "Liberalism":
                headlines.append("Constitutional reformers demand a national assembly.")
                c.legitimacy -= 0.5

        c.stability = max(0, min(100, c.stability))
        c.legitimacy = max(0, min(100, c.legitimacy))

    def generate_press(self, headlines: List[str], tax_income: float, trade_income: float, food_status: str):
        c = self.country

        if not headlines:
            headlines.append("The kingdom remains calm, though political clubs continue to whisper.")

        headlines.append(food_status)

        if tax_income > 0:
            headlines.append(f"The treasury gained {tax_income:.1f} crowns from domestic revenue.")
        else:
            headlines.append(f"The treasury lost {-tax_income:.1f} crowns after costs and corruption.")

        if trade_income > 0:
            headlines.append(f"Foreign trade added {trade_income:.1f} crowns to the treasury.")

        if c.press_freedom < 25:
            headlines.append("State newspapers praise the wisdom and continuity of the Crown.")
        elif c.press_freedom > 70:
            headlines.append("Independent editors debate the future of monarchy, reform, and popular sovereignty.")

        # Outlet-specific headlines.
        for outlet in c.media:
            if outlet.state_owned:
                if c.legitimacy < 50:
                    headlines.append(f"{outlet.name} denounces foreign lies and calls for unity behind the throne.")
                else:
                    headlines.append(f"{outlet.name} celebrates national stability under royal guidance.")
            elif outlet.can_publish_against_state(c.press_freedom, c.censorship):
                if c.corruption > 45:
                    headlines.append(f"{outlet.name} questions corruption inside the royal bureaucracy.")
                if c.repression > 55:
                    headlines.append(f"{outlet.name} reports growing fear of police powers.")
