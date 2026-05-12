from dataclasses import dataclass, field
from typing import Dict, List, Optional


IDEOLOGIES = [
    "Monarchism",
    "Conservatism",
    "Liberalism",
    "Socialism",
    "Communism",
    "Nationalism",
    "Ultranationalism",
]


@dataclass
class PopulationGroup:
    name: str
    size: int
    productivity: float
    happiness: float
    radicalism: float
    literacy: float
    unemployment: float
    wages: float
    ideology_support: Dict[str, float]

    def normalize_ideologies(self):
        total = sum(self.ideology_support.values())
        if total <= 0:
            equal = 100 / len(IDEOLOGIES)
            self.ideology_support = {ideology: equal for ideology in IDEOLOGIES}
            return

        for ideology in list(self.ideology_support.keys()):
            self.ideology_support[ideology] = max(0, self.ideology_support[ideology])

        total = sum(self.ideology_support.values())
        if total <= 0:
            equal = 100 / len(IDEOLOGIES)
            self.ideology_support = {ideology: equal for ideology in IDEOLOGIES}
            return

        for ideology in self.ideology_support:
            self.ideology_support[ideology] = round((self.ideology_support[ideology] / total) * 100, 2)

    def dominant_ideology(self) -> str:
        return max(self.ideology_support, key=self.ideology_support.get)

    def tax_contribution(self) -> float:
        employment_factor = 1 - (self.unemployment / 100)
        return self.size * self.productivity * employment_factor * 0.00001

    def food_demand(self) -> float:
        return self.size * 0.00002

    def update_mood(self, food_pressure: float, repression: float, economic_health: float):
        if food_pressure < 80:
            self.happiness -= 2.5
            self.radicalism += 1.5

        if self.unemployment > 12:
            self.happiness -= 1.2
            self.radicalism += 1.1

        if self.wages < 50:
            self.happiness -= 0.8
            self.radicalism += 0.7

        if repression > 50:
            self.happiness -= 0.8
            self.radicalism += 0.9

        if economic_health > 65:
            self.happiness += 0.8
            self.radicalism -= 0.5

        self.happiness = max(0, min(100, self.happiness))
        self.radicalism = max(0, min(100, self.radicalism))

    def update_ideology(self, press_freedom: float, censorship: float, industrialization: float, stability: float):
        # Ideology drift is intentionally simple in v0.1.
        # Later, this should be replaced with deeper social logic.

        free_ideas = press_freedom / 100
        state_control = censorship / 100
        industrial = industrialization / 100
        crisis = (100 - stability) / 100
        literacy_factor = self.literacy / 100

        # Educated groups drift toward liberalism when press is free.
        liberal_gain = free_ideas * literacy_factor * 0.7

        # Industrial workers drift toward socialism/communism under poor conditions.
        socialist_gain = industrial * crisis * 0.9
        communist_gain = industrial * crisis * (self.radicalism / 100) * 0.8

        # Conservative/monarchist support grows with censorship and stability.
        monarchist_gain = state_control * (stability / 100) * 0.7
        conservative_gain = state_control * 0.4

        # Nationalism grows during instability, but ultranationalism needs high radicalism.
        nationalist_gain = crisis * 0.45
        ultranationalist_gain = crisis * (self.radicalism / 100) * 0.65

        self.ideology_support["Liberalism"] += liberal_gain
        self.ideology_support["Socialism"] += socialist_gain
        self.ideology_support["Communism"] += communist_gain
        self.ideology_support["Monarchism"] += monarchist_gain
        self.ideology_support["Conservatism"] += conservative_gain
        self.ideology_support["Nationalism"] += nationalist_gain
        self.ideology_support["Ultranationalism"] += ultranationalist_gain

        # If the group is very unhappy, reduce loyalty to the old order.
        if self.happiness < 40:
            self.ideology_support["Monarchism"] -= 0.9
            self.ideology_support["Conservatism"] -= 0.4

        self.normalize_ideologies()


@dataclass
class Character:
    name: str
    role: str
    ideology: str
    ambition: float
    loyalty: float
    charisma: float
    popularity: float
    power: float
    corruption: float
    alive: bool = True

    def monthly_action_score(self) -> float:
        return (self.ambition * 0.35) + (self.charisma * 0.25) + (self.power * 0.25) + (self.popularity * 0.15)

    def is_likely_conspirator(self, government_ideology: str, stability: float) -> bool:
        if self.ideology == government_ideology:
            return False

        pressure = self.ambition + self.power + self.popularity + (100 - stability)
        return pressure > 250 and self.loyalty < 45


@dataclass
class Party:
    name: str
    ideology: str
    support: float
    militancy: float
    legality: str = "Legal"

    def update_legality(self, banned_ideologies: List[str]):
        if self.ideology in banned_ideologies:
            self.legality = "Banned"
        elif self.militancy > 70:
            self.legality = "Watched"
        else:
            self.legality = "Legal"


@dataclass
class PrisonSystem:
    capacity: int
    criminals: int
    political_prisoners: int
    brutality: float
    reform_level: float

    def total_prisoners(self) -> int:
        return self.criminals + self.political_prisoners

    def overcrowding(self) -> float:
        if self.capacity <= 0:
            return 100
        return max(0, ((self.total_prisoners() / self.capacity) - 1) * 100)

    def monthly_update(self, repression: float, unrest: float):
        # Higher repression creates more political prisoners.
        added_political = int((repression * unrest) / 100)
        self.political_prisoners += added_political

        # Better reform reduces ordinary criminal growth.
        criminal_growth = int(max(0, 10 - self.reform_level / 10))
        self.criminals += criminal_growth

        # Some prisoners leave every month.
        releases = int(self.total_prisoners() * 0.01)
        if self.criminals >= releases:
            self.criminals -= releases
        else:
            remaining = releases - self.criminals
            self.criminals = 0
            self.political_prisoners = max(0, self.political_prisoners - remaining)


@dataclass
class MediaOutlet:
    name: str
    ideology: str
    reach: float
    credibility: float
    state_owned: bool
    censorship_pressure: float

    def can_publish_against_state(self, press_freedom: float, censorship: float) -> bool:
        if self.state_owned:
            return False
        return press_freedom > 45 and censorship < 60 and self.credibility > 35


@dataclass
class ForeignCountry:
    name: str
    relation: float
    trade_value: float
    ideology: str

    def monthly_trade_income(self) -> float:
        relation_factor = max(0, self.relation) / 100
        return self.trade_value * relation_factor


@dataclass
class Country:
    name: str
    year: int
    month: int
    government_type: str
    government_ideology: str
    ruler_name: str
    treasury: float
    stability: float
    legitimacy: float
    food_supply: float
    industrialization: float
    press_freedom: float
    censorship: float
    repression: float
    corruption: float
    population_groups: List[PopulationGroup] = field(default_factory=list)
    characters: List[Character] = field(default_factory=list)
    parties: List[Party] = field(default_factory=list)
    media: List[MediaOutlet] = field(default_factory=list)
    foreign_countries: List[ForeignCountry] = field(default_factory=list)
    prisons: Optional[PrisonSystem] = None

    def total_population(self) -> int:
        return sum(group.size for group in self.population_groups)

    def average_happiness(self) -> float:
        if not self.population_groups:
            return 0
        weighted = sum(group.happiness * group.size for group in self.population_groups)
        return weighted / self.total_population()

    def average_radicalism(self) -> float:
        if not self.population_groups:
            return 0
        weighted = sum(group.radicalism * group.size for group in self.population_groups)
        return weighted / self.total_population()

    def total_ideology_support(self) -> Dict[str, float]:
        totals = {ideology: 0.0 for ideology in IDEOLOGIES}
        population = self.total_population()

        if population <= 0:
            return totals

        for group in self.population_groups:
            for ideology, support in group.ideology_support.items():
                totals[ideology] += support * group.size

        for ideology in totals:
            totals[ideology] = round(totals[ideology] / population, 2)

        return totals

    def dominant_public_ideology(self) -> str:
        support = self.total_ideology_support()
        return max(support, key=support.get)

    def advance_month(self):
        self.month += 1
        if self.month > 12:
            self.month = 1
            self.year += 1
