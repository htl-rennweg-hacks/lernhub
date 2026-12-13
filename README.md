# Lernhub

Inoffizielles Schülerprojekt (htl-rennweg-hacks) mit Übungsmaterial zum Lernen und zur Selbstkontrolle.
**Nicht von der Schule betrieben, geprüft oder freigegeben.**

Statische Seite, läuft auch auf alten Browsern (IE6/XP). Aufgaben mit Zufallszahlen und PDFs (bis zu 20 Übungsblätter pro Prüfung, je Aufgaben + Lösungen; Feld `"sheets"`, Standard 10) werden jede Nacht neu erzeugt.

## Beitragen
Repository: https://github.com/htl-rennweg-hacks/lernhub

1. Auf der Seite unter "KI-Prompt erstellen" den Prompt erzeugen und mit der KI die JSON-Datei bauen lassen.
2. Per Pull Request hochladen nach `exercises/<schule>/<fach>/<klasse>/<pruefung>.json`.
3. Der Bot prüft das Format und merged automatisch, wenn nur neue Dateien unter `exercises/` dabei sind.

Nur eigene oder frei lizenzierte Inhalte. Keine Kopien oder Abschriften aus Schulbüchern, Arbeitsblättern oder echten Schularbeiten (auch nicht umformuliert oder per KI nachgebaut). Mathe/rechnerische Fächer: Zufalls-Vorlagen sind Pflicht.

## Aufbau
- `exercises/` Inhalte (JSON)
- `generator/build.py` Generator (Python 3, keine Pakete), `generator/validate.py` Formatprüfung
- `site/` Quelltext der Seite (wird nach `_site` kopiert und per GitHub Actions veröffentlicht)
- `.github/workflows/` nächtlicher Build und PR-Bot

Lokal testen: `python generator/build.py`, dann `cd _site` und `python -m http.server`.

## Einrichtung
- Settings > Pages > Source = "GitHub Actions"; Custom Domain eintragen, "Enforce HTTPS" aus (für HTTP/XP)
- Settings > Actions > Workflow permissions = Read and write
- Branch-Protection ohne Pflicht-Review, sonst kann der Bot nicht mergen

## Lizenzen
- Code (`generator/`, `site/`, Workflows): MIT, siehe `LICENSE`
- Inhalte (`exercises/`): CC BY-SA 4.0, siehe `exercises/LICENSE.md`
