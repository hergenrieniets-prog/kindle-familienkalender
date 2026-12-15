# Kindle-Familienkalender

Erzeugt alle 30 Minuten ein Bild für einen alten Kindle (Paperwhite 3, 1072 × 1448):
Datum, Kalenderwoche, Wetter für Leer (Open-Meteo) und die Termine der nächsten 7 Tage
aus einem oder mehreren Google-Kalendern.

Der Kindle zeigt das Bild mit [KOReader](https://koreader.rocks) und dem Zusatz
[trmnl-koreader](https://github.com/usetrmnl/trmnl-koreader) an. Ein eigener Server ist
nicht nötig: GitHub Actions erstellt das Bild, GitHub Pages stellt es bereit.

## Einrichten (einmalig)

1. **Settings → Secrets and variables → Actions → New repository secret**
   - `ICAL_URLS`: die „Privatadresse im iCal-Format" aus Google Kalender.
     Mehrere Kalender: je Adresse eine Zeile. Optional ein Kürzel davor, das im Bild
     vor dem Termin steht, z. B. `S|https://calendar.google.com/...`
   - `BILD_GEHEIMNIS`: ein langer Zufallstext (mind. 16 Zeichen, nur Buchstaben und Ziffern).
     Er ist der geheime Teil der Bildadresse.
2. **Settings → Pages → Build and deployment → Source: GitHub Actions**
3. **Actions → Kalenderbild erstellen → Run workflow** einmal starten.

## Kindle

In KOReader unter *Werkzeuge → TRMNL Display → Configure TRMNL*:

- **Base URL**: `https://<github-name>.github.io/kindle-familienkalender/<BILD_GEHEIMNIS>`
- **API Key**: beliebiger Text (wird hier nicht geprüft, darf aber nicht leer sein)

## Anpassen

Ort, Zeitzone, Anzahl Tage und Aktualisierung stehen in `einstellungen.json`.

## Zum Testen auf dem PC

```
pip install -r requirements.txt
ICAL_URLS=test/familie.ics BILD_GEHEIMNIS=testtesttesttest1234 TEST_WETTER=test/wetter.json python render.py
```

Schrift: [Inter](https://rsms.me/inter/) (SIL Open Font License, siehe `fonts/`).
