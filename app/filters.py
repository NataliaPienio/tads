def format_date(value):
    if value is None:
        return ""
    return value.strftime("%d.%m.%Y")


def register_filters(app):
    app.add_template_filter(format_date, "format_date")