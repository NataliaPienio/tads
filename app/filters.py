from datetime import date


def format_date(value):
    if value is None:
        return ""
    return value.strftime("%d.%m.%Y")


def plural_pl(number, one, few, many):
    if number == 1:
        return one
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return few
    return many


def pet_age(birth_date, today=None):
    if birth_date is None:
        return "brak danych"
    today = today or date.today()
    months = (today.year - birth_date.year) * 12 + today.month - birth_date.month
    if today.day < birth_date.day:
        months -= 1
    if months < 0:
        return "brak danych"
    years, rest = divmod(months, 12)
    if years == 0:
        return f"{rest} {plural_pl(rest, 'miesiąc', 'miesiące', 'miesięcy')}"
    return f"{years} {plural_pl(years, 'rok', 'lata', 'lat')}"

def format_money(grosze):
    if grosze is None:
        return ""
    sign = "-" if grosze < 0 else ""
    zloty, rest = divmod(abs(grosze), 100)
    thousands = f"{zloty:,}".replace(",", "\u00a0")
    return f"{sign}{thousands},{rest:02d} zł"

def register_filters(app):
    app.add_template_filter(format_date, "format_date")
    app.add_template_filter(pet_age, "pet_age")
    app.add_template_filter(format_money, "format_money")