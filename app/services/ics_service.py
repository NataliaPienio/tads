from datetime import datetime, timedelta, timezone


def escape_text(value):
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def build_ics(events, app_name):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:-//{app_name}//PL",
        "CALSCALE:GREGORIAN",
    ]
    for event in events:
        start = event.due_date
        end = start + timedelta(days=1)
        lines += [
            "BEGIN:VEVENT",
            f"UID:event-{event.id}@petplanner",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
            f"SUMMARY:{escape_text(event.pet.name + ': ' + event.title)}",
        ]
        if event.notes:
            lines.append(f"DESCRIPTION:{escape_text(event.notes)}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"