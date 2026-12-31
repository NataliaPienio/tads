SPECIES_CHOICES = [
    ("pies", "Pies"),
    ("kot", "Kot"),
    ("krolik", "Królik"),
    ("ptak", "Ptak"),
    ("gryzon", "Gryzoń"),
    ("inne", "Inne"),
]

SPECIES_LABELS = dict(SPECIES_CHOICES)

EVENT_TYPES = [
    ("szczepienie", "Szczepienie"),
    ("wizyta", "Wizyta u weterynarza"),
    ("odrobaczanie", "Odrobaczanie"),
    ("pchly_kleszcze", "Środek na pchły i kleszcze"),
    ("groomer", "Fryzjer / pielęgnacja"),
    ("urodziny", "Urodziny"),
    ("inne", "Inne"),
]

REPEAT_CHOICES = [
    ("none", "Jednorazowo"),
    ("monthly", "Co miesiąc"),
    ("quarterly", "Co 3 miesiące"),
    ("half_yearly", "Co 6 miesięcy"),
    ("yearly", "Co rok"),
]

REPEAT_MONTHS = {
    "none": 0,
    "monthly": 1,
    "quarterly": 3,
    "half_yearly": 6,
    "yearly": 12,
}

EVENT_TYPE_LABELS = dict(EVENT_TYPES)
REPEAT_LABELS = dict(REPEAT_CHOICES)

EXPENSE_CATEGORIES = [
    ("karma", "Karma"),
    ("weterynarz", "Weterynarz i leki"),
    ("akcesoria", "Akcesoria"),
    ("zabawki", "Zabawki"),
    ("pielegnacja", "Pielęgnacja"),
    ("ubezpieczenie", "Ubezpieczenie"),
    ("inne", "Inne"),
]

EXPENSE_CATEGORY_LABELS = dict(EXPENSE_CATEGORIES)

ROLE_USER = "user"
ROLE_ADMIN = "admin"