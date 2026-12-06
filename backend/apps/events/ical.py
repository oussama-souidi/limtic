"""iCalendar export (RFC 5545) of the lab's events, so visitors can follow the agenda."""

import re
from datetime import UTC, timedelta

from django.utils import timezone
from django.utils.html import strip_tags

PRODID = "-//LIMTIC//Agenda//FR"


def _escape(text: str) -> str:
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return re.sub(r"\r?\n", "\\\\n", text)


def _fold(line: str) -> str:
    """Lines longer than 75 octets continue on the next line after a space (§3.1)."""
    out, chunk = [], b""
    for ch in line:
        b = ch.encode()
        if len(chunk) + len(b) > (75 if not out else 74):
            out.append(chunk.decode())
            chunk = b""
        chunk += b
    out.append(chunk.decode())
    return "\r\n ".join(out)


def _utc(dt) -> str:
    return dt.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def calendar(events, base_url: str, host: str) -> str:
    stamp = _utc(timezone.now())
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODID}", "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:LIMTIC"]
    for e in events:
        end = e.date_fin or e.date_debut + timedelta(hours=2)
        description = re.sub(r"\s+", " ", strip_tags(e.description)).strip()
        lines += ["BEGIN:VEVENT", f"UID:evenement-{e.pk}@{host}", f"DTSTAMP:{stamp}",
                  f"DTSTART:{_utc(e.date_debut)}", f"DTEND:{_utc(end)}",
                  f"SUMMARY:{_escape(e.titre)}", f"URL:{base_url}/evenements/{e.slug}",
                  f"CATEGORIES:{_escape(e.get_type_display())}"]
        if e.lieu:
            lines.append(f"LOCATION:{_escape(e.lieu)}")
        if description:
            lines.append(f"DESCRIPTION:{_escape(description[:1000])}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "".join(_fold(line) + "\r\n" for line in lines)
