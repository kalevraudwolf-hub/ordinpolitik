import json
from pathlib import Path

from simulation.models import (
    Country,
    PopulationGroup,
    Character,
    Party,
    MediaOutlet,
    ForeignCountry,
    PrisonSystem,
    IDEOLOGIES,
)


def _fill_ideologies(raw):
    result = {ideology: 0.0 for ideology in IDEOLOGIES}
    result.update(raw or {})
    return result


def load_country(path: str) -> Country:
    data = json.loads(Path(path).read_text(encoding="utf-8"))

    population_groups = [
        PopulationGroup(
            name=item["name"],
            size=item["size"],
            productivity=item["productivity"],
            happiness=item["happiness"],
            radicalism=item["radicalism"],
            literacy=item["literacy"],
            unemployment=item["unemployment"],
            wages=item["wages"],
            ideology_support=_fill_ideologies(item.get("ideology_support", {})),
        )
        for item in data["population_groups"]
    ]

    for group in population_groups:
        group.normalize_ideologies()

    characters = [
        Character(
            name=item["name"],
            role=item["role"],
            ideology=item["ideology"],
            ambition=item["ambition"],
            loyalty=item["loyalty"],
            charisma=item["charisma"],
            popularity=item["popularity"],
            power=item["power"],
            corruption=item["corruption"],
        )
        for item in data["characters"]
    ]

    parties = [
        Party(
            name=item["name"],
            ideology=item["ideology"],
            support=item["support"],
            militancy=item["militancy"],
            legality=item.get("legality", "Legal"),
        )
        for item in data["parties"]
    ]

    media = [
        MediaOutlet(
            name=item["name"],
            ideology=item["ideology"],
            reach=item["reach"],
            credibility=item["credibility"],
            state_owned=item["state_owned"],
            censorship_pressure=item["censorship_pressure"],
        )
        for item in data["media"]
    ]

    foreign_countries = [
        ForeignCountry(
            name=item["name"],
            relation=item["relation"],
            trade_value=item["trade_value"],
            ideology=item["ideology"],
        )
        for item in data["foreign_countries"]
    ]

    prisons = PrisonSystem(
        capacity=data["prisons"]["capacity"],
        criminals=data["prisons"]["criminals"],
        political_prisoners=data["prisons"]["political_prisoners"],
        brutality=data["prisons"]["brutality"],
        reform_level=data["prisons"]["reform_level"],
    )

    return Country(
        name=data["name"],
        year=data["year"],
        month=data["month"],
        government_type=data["government_type"],
        government_ideology=data["government_ideology"],
        ruler_name=data["ruler_name"],
        treasury=data["treasury"],
        stability=data["stability"],
        legitimacy=data["legitimacy"],
        food_supply=data["food_supply"],
        industrialization=data["industrialization"],
        press_freedom=data["press_freedom"],
        censorship=data["censorship"],
        repression=data["repression"],
        corruption=data["corruption"],
        population_groups=population_groups,
        characters=characters,
        parties=parties,
        media=media,
        foreign_countries=foreign_countries,
        prisons=prisons,
    )
