#!/usr/bin/env python3
"""Erzeugt das Kindle-Bild: Familienkalender (Google iCal) + Kalenderwoche + Wetter.

Umgebungsvariablen (in GitHub unter Settings -> Secrets and variables -> Actions):
  ICAL_URLS      Eine oder mehrere geheime iCal-Adressen, je Zeile eine.
                 Optional mit Kürzel davor:  "H|https://calendar.google.com/..."
  BILD_GEHEIMNIS Geheimer Ordnername, unter dem das Bild veröffentlicht wird.
  BASIS_URL      Wird vom Workflow gesetzt (https://<name>.github.io/<projekt>).

Einstellungen ohne Geheimnis stehen in einstellungen.json.
"""
import datetime as dt
import json
import math
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent
FONTS = HIER / "fonts"
EINST = json.loads((HIER / "einstellungen.json").read_text(encoding="utf-8"))
TZ = ZoneInfo(EINST.get("zeitzone", "Europe/Berlin"))
B, H = EINST.get("breite", 1072), EINST.get("hoehe", 1448)
RAND = 56

WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
WT_KURZ = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


F = {
    "tag": font("InterDisplay-Bold.otf", 84),
    "datum": font("Inter-Medium.otf", 40),
    "kw_klein": font("Inter-SemiBold.otf", 26),
    "kw": font("InterDisplay-Bold.otf", 76),
    "temp": font("InterDisplay-Bold.otf", 104),
    "wetter": font("Inter-Medium.otf", 30),
    "wetter_klein": font("Inter-Regular.otf", 26),
    "vt_tag": font("Inter-SemiBold.otf", 30),
    "vt_temp": font("Inter-Medium.otf", 28),
    "tagkopf": font("Inter-Bold.otf", 34),
    "zeit": font("Inter-SemiBold.otf", 30),
    "titel": font("Inter-Regular.otf", 32),
    "kuerzel": font("Inter-Bold.otf", 22),
    "fuss": font("Inter-Regular.otf", 22),
}


# ---------------------------------------------------------------- Wetter
WMO = {  # Open-Meteo Wettercode -> (Text, Symbol)
    0: ("Sonnig", "sonne"), 1: ("Meist sonnig", "sonne_wolke"),
    2: ("Teils bewölkt", "sonne_wolke"), 3: ("Bedeckt", "wolke"),
    45: ("Nebel", "nebel"), 48: ("Nebel mit Reif", "nebel"),
    51: ("Leichter Niesel", "regen"), 53: ("Niesel", "regen"), 55: ("Starker Niesel", "regen"),
    56: ("Glätte, Niesel", "regen"), 57: ("Glätte, Niesel", "regen"),
    61: ("Leichter Regen", "regen"), 63: ("Regen", "regen"), 65: ("Starker Regen", "regen"),
    66: ("Glatteisregen", "regen"), 67: ("Glatteisregen", "regen"),
    71: ("Leichter Schnee", "schnee"), 73: ("Schnee", "schnee"), 75: ("Starker Schnee", "schnee"),
    77: ("Schneegriesel", "schnee"), 80: ("Regenschauer", "regen"), 81: ("Regenschauer", "regen"),
    82: ("Starke Schauer", "regen"), 85: ("Schneeschauer", "schnee"), 86: ("Schneeschauer", "schnee"),
    95: ("Gewitter", "gewitter"), 96: ("Hagelgewitter", "gewitter"),
    99: ("Hagelgewitter", "gewitter"),
}


def wetter_laden():
    ort = EINST["ort"]
    r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=30, params={
        "latitude": ort["breitengrad"], "longitude": ort["laengengrad"],
        "current": "temperature_2m,weather_code,wind_speed_10m",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": EINST.get("zeitzone", "Europe/Berlin"), "forecast_days": 4,
        "wind_speed_unit": "kmh",
    })
    r.raise_for_status()
    return r.json()


def symbol(d, art, cx, cy, s):
    """Zeichnet ein einfaches Wettersymbol, Mittelpunkt cx/cy, Größe s."""
    w = max(3, s // 14)

    def sonne(x, y, r):
        d.ellipse([x - r, y - r, x + r, y + r], outline=0, width=w)
        for i in range(8):
            a = i * math.pi / 4
            d.line([x + math.cos(a) * r * 1.4, y + math.sin(a) * r * 1.4,
                    x + math.cos(a) * r * 1.85, y + math.sin(a) * r * 1.85], fill=0, width=w)

    def wolke(x, y, k, fuell=255):
        # k = Breite der Wolke
        teile = [(x - k * 0.26, y + k * 0.02, k * 0.18), (x + k * 0.02, y - k * 0.12, k * 0.26),
                 (x + k * 0.28, y + k * 0.04, k * 0.16)]
        unten = y + k * 0.2

        def form(einzug, farbe):
            for (px, py, r) in teile:
                r -= einzug
                d.ellipse([px - r, py - r, px + r, py + r], fill=farbe)
            d.rounded_rectangle([x - k * 0.26 + einzug, y, x + k * 0.28 - einzug, unten - einzug],
                                radius=max(1, k * 0.16 - einzug), fill=farbe)
        form(0, 0)        # schwarze Außenform
        form(w, fuell)    # innen weiß -> ergibt eine saubere Umrisslinie

    if art == "sonne":
        sonne(cx, cy, s * 0.24)
    elif art == "sonne_wolke":
        sonne(cx - s * 0.14, cy - s * 0.14, s * 0.17)
        wolke(cx + s * 0.06, cy + s * 0.1, s * 0.78)
    elif art == "wolke":
        wolke(cx, cy + s * 0.02, s * 0.9)
    elif art == "nebel":
        wolke(cx, cy - s * 0.12, s * 0.8)
        for i in range(3):
            yy = cy + s * (0.16 + i * 0.1)
            d.line([cx - s * 0.35 + i * 8, yy, cx + s * 0.35 - i * 8, yy], fill=0, width=w)
    elif art in ("regen", "schnee", "gewitter"):
        wolke(cx, cy - s * 0.12, s * 0.85)
        for i in range(3):
            x = cx - s * 0.22 + i * s * 0.22
            y = cy + s * 0.22
            if art == "regen":
                d.line([x + 6, y - 6, x - 6, y + 14], fill=0, width=w)
            elif art == "schnee":
                r = s * 0.035
                d.ellipse([x - r, y - r + 4, x + r, y + r + 4], fill=0)
        if art == "gewitter":
            p = [(cx + s * 0.02, cy + s * 0.08), (cx - s * 0.1, cy + s * 0.28), (cx, cy + s * 0.28),
                 (cx - s * 0.08, cy + s * 0.46), (cx + s * 0.14, cy + s * 0.2), (cx + s * 0.03, cy + s * 0.2)]
            d.polygon(p, fill=0)


# ---------------------------------------------------------------- Kalender
def kalender_laden(start, ende):
    import icalendar
    import recurring_ical_events

    zeilen = [z.strip() for z in os.environ.get("ICAL_URLS", "").splitlines() if z.strip()]
    termine, fehler = [], 0
    for zeile in zeilen:
        kuerzel, url = (zeile.split("|", 1) if "|" in zeile[:12] else ("", zeile))
        try:
            if url.startswith("http"):
                r = requests.get(url, timeout=30)
                r.raise_for_status()
                daten = r.content
            else:  # lokale Datei (zum Testen)
                daten = Path(url).read_bytes()
            cal = icalendar.Calendar.from_ical(daten)
            for ev in recurring_ical_events.of(cal).between(start, ende):
                termine.append(termin_aus(ev, kuerzel.strip()))
        except Exception as e:  # ein kaputter Kalender soll den Rest nicht verhindern
            fehler += 1
            print(f"Kalender {zeilen.index(zeile) + 1} konnte nicht geladen werden: {type(e).__name__}",
                  file=sys.stderr)
    return [t for t in termine if t], fehler


def termin_aus(ev, kuerzel):
    if str(ev.get("STATUS", "")).upper() == "CANCELLED":
        return None
    s, e = ev.get("DTSTART").dt, (ev.get("DTEND").dt if ev.get("DTEND") else None)
    titel = str(ev.get("SUMMARY", "(ohne Titel)")).strip() or "(ohne Titel)"
    if isinstance(s, dt.datetime):
        s = (s if s.tzinfo else s.replace(tzinfo=TZ)).astimezone(TZ)
        e = (e if (e and e.tzinfo) else (e.replace(tzinfo=TZ) if e else s)).astimezone(TZ)
        return {"ganztags": False, "start": s, "ende": e, "titel": titel, "kuerzel": kuerzel}
    e = e or (s + dt.timedelta(days=1))
    return {"ganztags": True, "start": s, "ende": e, "titel": titel, "kuerzel": kuerzel}


def termine_an(tag, termine):
    liste = []
    for t in termine:
        if t["ganztags"]:
            if t["start"] <= tag < t["ende"]:
                liste.append(t)
        else:
            tag_start = dt.datetime.combine(tag, dt.time(), TZ)
            tag_ende = tag_start + dt.timedelta(days=1)
            if t["start"] < tag_ende and t["ende"] > tag_start or t["start"] == tag_start:
                liste.append(t)
    return sorted(liste, key=lambda t: (not t["ganztags"],
                                        t["start"] if not t["ganztags"] else dt.datetime.min.replace(tzinfo=TZ),
                                        t["titel"]))


# ---------------------------------------------------------------- Zeichnen
def kuerzen(d, text, f, max_b):
    if d.textlength(text, font=f) <= max_b:
        return text
    while text and d.textlength(text + "…", font=f) > max_b:
        text = text[:-1]
    return text.rstrip() + "…"


def zeichnen(jetzt, wetter, termine, kal_fehler):
    img = Image.new("L", (B, H), 255)
    d = ImageDraw.Draw(img)
    heute = jetzt.date()

    # Kopf: Wochentag, Datum, KW
    d.text((RAND, 44), WOCHENTAGE[heute.weekday()], font=F["tag"], fill=0)
    d.text((RAND + 4, 146), f"{heute.day}. {MONATE[heute.month - 1]} {heute.year}", font=F["datum"], fill=60)
    kw = heute.isocalendar()[1]
    kw_b = 190
    x0 = B - RAND - kw_b
    d.rounded_rectangle([x0, 48, B - RAND, 196], radius=22, fill=0)
    d.text((x0 + kw_b / 2, 78), "WOCHE", font=F["kw_klein"], fill=255, anchor="mm")
    d.text((x0 + kw_b / 2, 140), str(kw), font=F["kw"], fill=255, anchor="mm")

    y = 232
    d.line([RAND, y, B - RAND, y], fill=0, width=3)

    # Wetter
    y += 28
    if wetter:
        c, t = wetter["current"], wetter["daily"]
        text, art = WMO.get(c["weather_code"], ("", "wolke"))
        symbol(d, art, RAND + 80, y + 82, 160)
        temp = f"{round(c['temperature_2m'])}°"
        d.text((RAND + 190, y + 2), temp, font=F["temp"], fill=0)
        tx = RAND + 190 + d.textlength(temp, font=F["temp"]) + 26
        d.text((tx, y + 22), text, font=F["wetter"], fill=0)
        d.text((tx, y + 62), f"↑ {round(t['temperature_2m_max'][0])}°   ↓ {round(t['temperature_2m_min'][0])}°",
               font=F["wetter_klein"], fill=40)
        regen = t["precipitation_probability_max"][0]
        d.text((tx, y + 98), f"Regen {regen if regen is not None else '–'} %", font=F["wetter_klein"], fill=40)
        d.text((tx, y + 132), f"Wind {round(c['wind_speed_10m'])} km/h", font=F["wetter_klein"], fill=40)
        # nächste 3 Tage
        spalte = 122
        xs = B - RAND - 3 * spalte
        # Platz prüfen, sonst Vorschau weglassen
        if xs > tx + max(d.textlength(text, font=F["wetter"]), 200) + 10:
            for i in range(1, 4):
                tag = dt.date.fromisoformat(t["time"][i])
                cx = xs + (i - 1) * spalte + spalte / 2
                d.text((cx, y + 8), WT_KURZ[tag.weekday()], font=F["vt_tag"], fill=0, anchor="mt")
                symbol(d, WMO.get(t["weather_code"][i], ("", "wolke"))[1], cx, y + 84, 74)
                d.text((cx, y + 132), f"{round(t['temperature_2m_max'][i])}° / {round(t['temperature_2m_min'][i])}°",
                       font=F["vt_temp"], fill=40, anchor="mt")
    else:
        d.text((RAND, y + 50), "Wetter gerade nicht verfügbar", font=F["wetter"], fill=80)
    y += 184
    d.line([RAND, y, B - RAND, y], fill=0, width=3)

    # Termine
    y += 26
    tage = EINST.get("tage_vorschau", 7)
    unten = H - 96
    zeit_b = 200
    ausgelassen = 0
    for i in range(tage):
        tag = heute + dt.timedelta(days=i)
        liste = termine_an(tag, termine)
        if i >= 2 and not liste:  # leere Tage ab übermorgen überspringen
            continue
        if y + 58 + 48 > unten:  # Platz für Tageskopf + mindestens 1 Zeile
            ausgelassen += len(liste)
            continue
        name = "Heute" if i == 0 else "Morgen" if i == 1 else WOCHENTAGE[tag.weekday()]
        kopf = f"{name}  ·  {WT_KURZ[tag.weekday()]} {tag.day:02d}.{tag.month:02d}."
        if i == 0:
            d.rounded_rectangle([RAND - 12, y - 6, B - RAND + 12, y + 46], radius=10, fill=225)
        d.text((RAND, y), kopf, font=F["tagkopf"], fill=0)
        y += 58
        if not liste:
            d.text((RAND + zeit_b, y), "Keine Termine", font=F["titel"], fill=110)
            y += 48
        for n, t in enumerate(liste):
            if y + 44 > unten:
                ausgelassen += len(liste) - n
                break
            if t["ganztags"]:
                zeit = "ganztags"
            elif t["start"].date() < tag:
                zeit = f"bis {t['ende']:%H:%M}" if t["ende"].date() == tag else "ganztags"
            else:
                zeit = f"{t['start']:%H:%M}"
                if t["ende"] > t["start"] and t["ende"].date() == tag:
                    zeit += f"–{t['ende']:%H:%M}"
            f_zeit = F["zeit"] if len(zeit) <= 5 else F["wetter_klein"]
            d.text((RAND, y + (0 if len(zeit) <= 5 else 4)), zeit, font=f_zeit, fill=0)
            x = RAND + zeit_b
            if t["kuerzel"]:
                kb = d.textlength(t["kuerzel"], font=F["kuerzel"]) + 20
                d.rounded_rectangle([x, y + 3, x + kb, y + 37], radius=8, outline=0, width=2)
                d.text((x + kb / 2, y + 20), t["kuerzel"], font=F["kuerzel"], fill=0, anchor="mm")
                x += kb + 14
            d.text((x, y), kuerzen(d, t["titel"], F["titel"], B - RAND - x), font=F["titel"], fill=0)
            y += 48
        y += 18
    if ausgelassen:
        wort = "weiterer Termin" if ausgelassen == 1 else "weitere Termine"
        d.text((RAND, H - 44), f"… und {ausgelassen} {wort}", font=F["fuss"], fill=60)

    # Fuß
    fuss = f"Aktualisiert {jetzt:%d.%m. %H:%M} Uhr"
    if kal_fehler:
        fuss += f"  ·  {kal_fehler} Kalender nicht erreichbar"
    d.line([RAND, H - 52, B - RAND, H - 52], fill=180, width=2)
    d.text((B - RAND, H - 40), fuss, font=F["fuss"], fill=90, anchor="ra")
    return img


def main():
    jetzt = dt.datetime.now(TZ)
    if os.environ.get("TEST_JETZT"):
        jetzt = dt.datetime.fromisoformat(os.environ["TEST_JETZT"]).replace(tzinfo=TZ)
    start = dt.datetime.combine(jetzt.date(), dt.time(), TZ)
    ende = start + dt.timedelta(days=EINST.get("tage_vorschau", 7))

    if os.environ.get("TEST_WETTER"):
        wetter = json.loads(Path(os.environ["TEST_WETTER"]).read_text())
    else:
        try:
            wetter = wetter_laden()
        except Exception as e:
            print(f"Wetter nicht geladen: {type(e).__name__}", file=sys.stderr)
            wetter = None
    termine, fehler = kalender_laden(start, ende)
    img = zeichnen(jetzt, wetter, termine, fehler)

    geheim = os.environ.get("BILD_GEHEIMNIS", "").strip()
    if len(geheim) < 16:
        sys.exit("BILD_GEHEIMNIS fehlt oder ist kürzer als 16 Zeichen.")
    basis = os.environ.get("BASIS_URL", "").rstrip("/")
    ordner = HIER / "ausgabe" / geheim
    (ordner / "api").mkdir(parents=True, exist_ok=True)
    name = f"kalender-{jetzt:%Y%m%d-%H%M}.png"
    img.save(ordner / name, optimize=True)
    (ordner / "api" / "display").write_text(json.dumps({
        "image_url": f"{basis}/{geheim}/{name}",
        "filename": name,
        "refresh_rate": EINST.get("aktualisierung_sekunden", 1800),
    }), encoding="utf-8")
    (HIER / "ausgabe" / "index.html").write_text("<!doctype html><title>.</title>", encoding="utf-8")
    (HIER / "ausgabe" / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Fertig: {len(termine)} Termine, Wetter {'ok' if wetter else 'fehlt'}.")


if __name__ == "__main__":
    main()
