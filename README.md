# EuroJackpotOracle

Ein Python-Lernprojekt fuer Datenanalyse, Statistik und softwaretechnisch saubere Verarbeitung historischer Eurojackpot-Ziehungen.

## Wichtiger Hinweis

Dieses Projekt **macht keine Gewinnversprechen** und liefert **keine echte Vorhersagegarantie**.
Lotterien sind mathematisch zufaellig bzw. nahe unabhaengig. Alle Auswertungen dienen nur Lern-, Analyse- und Experimentierzwecken.

## Ziele

- Historische Ziehungen sammeln (zunaechst robust im Mock- und CSV-Modus)
- Daten normalisieren und validieren
- Statistische Kennzahlen und Reports erzeugen
- Heuristische/stochastische Tippvorschlaege testen
- Modulare, erweiterbare Python-Struktur mit Tests

## Installation

1. Virtuelle Umgebung anlegen:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

1. Paket installieren:

```powershell
pip install -e .
```

## Schnellstart

```powershell
tools\run_mock.bat
```

Oder direkt per CLI:

```powershell
python -m eurojackpotoracle mock
python -m eurojackpotoracle stats
python -m eurojackpotoracle suggest --count 10
python -m eurojackpotoracle backtest
```

## Datenimport

### Verfuegbare Quellen

- `mock`: generiert reproduzierbare Demo-Daten
- `csv`: liest eine vorhandene CSV-Datei

### Eigene CSV importieren

Lege eine Datei ab, z. B. unter `data/raw/` oder `data/samples/`, und starte:

```powershell
python -m eurojackpotoracle ingest --source csv --file data\raw\meine_ziehungen.csv
```

Optional (wenn `openpyxl` installiert ist):

```powershell
python -m eurojackpotoracle ingest --source excel --file data\raw\meine_ziehungen.xlsx
```

Das Zielschema ist in `docs/data-schema.md` dokumentiert.

Hinweise:

- Historische Dateien bitte manuell aus offiziellen/serioesen Archiven herunterladen und in `data/raw/` ablegen.
- Unterschiedliche Fremdformate werden tolerant gemappt, aber es gibt keine Garantie, dass jedes Layout automatisch passt.
- Nach erfolgreichem Import:

```powershell
python -m eurojackpotoracle stats
python -m eurojackpotoracle backtest
```

Wenn keine verlaessliche, automatisiert abrufbare, rechtlich saubere Live-Quelle konfiguriert ist, bleibt der Import absichtlich bei Mock/CSV.
Das Modul `data_sources.py` ist fuer spaetere, nachvollziehbare Quellen vorbereitet (z. B. offizielle Lotto-Seiten mit robustem Parser und Source-Logging).

## Befehle

- `python -m eurojackpotoracle mock`
  - erzeugt Demo-Daten in `data/processed/eurojackpot_draws.csv` und `data/processed/draw_numbers_long.csv`
- `python -m eurojackpotoracle ingest --source mock`
  - identisch zum Mock-Import
- `python -m eurojackpotoracle ingest --source csv --file <pfad>`
  - importiert CSV in das Normalisierungs-/Zielschema
- `python -m eurojackpotoracle stats`
  - berechnet Kennzahlen und erzeugt CSV-Reports
- `python -m eurojackpotoracle suggest --count 10`
  - erzeugt 10 gueltige Tippvorschlaege (mehrere Strategien, Rich-Tabellen)
- `python -m eurojackpotoracle suggest-one --strategy hybrid_score --candidates 1000`
  - erzeugt genau einen Tipp mit dem hoechsten Score aus vielen Kandidaten
- `python -m eurojackpotoracle backtest`
  - einfacher Walk-Forward-Vergleich gegen historische Ziehungen

## Einzelnen Tipp erzeugen

Fuer schnelles Abtippen stehen Batch-Dateien pro Strategie bereit. Jede Datei erzeugt intern viele Kandidaten und gibt nur den besten Einzeltipp aus.

Beispiele:

```powershell
tools\oracle_best_hybrid.bat
tools\oracle_best_all.bat
```

Hinweis:

- Der ausgegebene Tipp ist ein heuristischer/statistischer Testvorschlag und keine Gewinnvorhersage.
- Fuer sinnvollere Heuristik sollte vorher eine echte historische Datenbasis importiert sein.

## Reports

Bei `stats` entstehen unter `reports/` u. a.:

- `frequency_main.csv`
- `frequency_euro.csv`
- `frequency_by_month.csv`
- `frequency_by_year.csv`
- `frequency_by_weekday.csv`
- `pair_frequencies_main.csv`
- `oracle_suggestions.csv`

## Tests

```powershell
pytest
```

Oder:

```powershell
tools\run_tests.bat
```

## Annahmen

- Eurojackpot-Regelwerk: 5 aus 50, 2 aus 12
- `main_1..main_5` und `euro_1..euro_2` werden immer sortiert gespeichert
- Ziehungsreihenfolge (`*_draw_order_*`) bleibt leer, falls unbekannt
- Datumsformat immer ISO `YYYY-MM-DD`
- Keine stillen Exceptions: Fehler werden mit klarer Meldung ausgegeben

## Naechste Ausbaustufen

- Robuster Live-Importer mit Quellversionierung und Parser-Tests
- Erweiterter Backtest (mehr Metriken/Gewinnklassen)
- Feature-Store fuer weitere ML-Experimente
- Visualisierung (z. B. Streamlit oder Notebooks) als zusaetzliches Lernmodul
