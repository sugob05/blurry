# blurry-light CLI

Dieses Verzeichnis enthält ein Kommandozeilenbeispiel für das Bildanalyse-Werkzeug `blurry-light`. Das Skript analysiert einzelne Bilddateien oder ganze Verzeichnisse und exportiert die ermittelten Ergebnisse als Bericht im CSV- oder XLSX-Format.

Die CLI eignet sich insbesondere, wenn du:

- viele Bilder gesammelt in einem Batch prüfen möchtest,
- Unschärfe, leere Seiten, Bildrauschen oder perspektivische Verzerrungen erkennen willst,
- technische Metadaten wie Bildgröße, MIME-Typen, EXIF/XMP/IPTC auslesen möchtest,
- kryptografische und perzeptuelle Hashes berechnen willst,
- maschinenlesbare Reports für Qualitätssicherung, Archivierung oder Ingest-Prozesse erzeugen möchtest.

## Inhalt

- [Überblick](#überblick)
- [Projektstruktur](#projektstruktur)
- [Voraussetzungen](#voraussetzungen)
- [Installation und lokale Ausführung](#installation-und-lokale-ausführung)
- [Grundlegende Verwendung](#grundlegende-verwendung)
- [CLI-Optionen](#cli-optionen)
- [Unterstützte Eingabeformate](#unterstützte-eingabeformate)
- [Verfügbare Berichtsspalten](#verfügbare-berichtsspalten)
- [Beispiele](#beispiele)
- [Docker-Nutzung](#docker-nutzung)
- [Ausgabe und Report-Dateien](#ausgabe-und-report-dateien)
- [Typische Einsatzszenarien](#typische-einsatzszenarien)
- [Fehlerbehebung](#fehlerbehebung)

## Überblick

Der Einstiegspunkt ist `main.py`. Das Programm akzeptiert einen oder mehrere Eingabepfade. Jeder Eingabepfad kann sein:

- eine einzelne Bilddatei,
- ein Verzeichnis,
- oder eine Mischung aus Dateien und Verzeichnissen.

Das Skript löst alle unterstützten Bilddateien auf, durchsucht Verzeichnisse optional rekursiv, berechnet die ausgewählten Metriken und schreibt die Ergebnistabelle in das gewünschte Ausgabeverzeichnis.

Standardmäßig macht die CLI Folgendes:

- sie durchsucht nur die direkt angegebene Verzeichnisebene, solange `--recursive` nicht gesetzt ist,
- sie erzeugt einen CSV-Report,
- sie verwendet als Dateinamen `blurry_light_report.csv`,
- sie exportiert standardmäßig alle vordefinierten Berichtsspalten,
- sie berechnet `MD5`, `SHA256` und `PHASH`, wenn die Spalte `hashes` aktiv ist.

## Projektstruktur

```text
blurry-light/examples/CLI/
├── __init__.py
├── main.py
├── README.md
├── README.de.md
└── Dockerfile
```

Die CLI importiert die eigentliche Bibliothek aus `blurry-light/lib/blurry/blurry_light.py`, indem das Projektverzeichnis `lib` zur Laufzeit in `sys.path` aufgenommen wird.

## Voraussetzungen

### Python-Abhängigkeiten

Die CLI verwendet die in `blurry-light/requirements.txt` definierten Pakete. Wichtige Abhängigkeiten sind unter anderem:

- `opencv-python`
- `opencv-contrib-python`
- `numpy`
- `pillow`
- `python-magic`
- `pandas`
- `openpyxl`

### Systempakete

Je nach Umgebung benötigen OpenCV und die MIME-Erkennung zusätzliche Betriebssystembibliotheken. Auf Debian-/Ubuntu-artigen Systemen werden typischerweise diese Pakete gebraucht:

```bash
apt-get update && apt-get install -y \
  libgl1 \
  libglib2.0-0 \
  libmagic1
```

Wenn `openpyxl` fehlt, funktioniert der XLSX-Export nicht. CSV ist die einfachere und robustere Alternative.

## Installation und lokale Ausführung

Vom Repository-Root aus:

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r blurry-light/requirements.txt
```

Danach kann die CLI direkt gestartet werden:

```bash
python blurry-light/examples/CLI/main.py --help
```

## Grundlegende Verwendung

Allgemeine Syntax:

```bash
python blurry-light/examples/CLI/main.py [OPTIONEN] INPUT [INPUT ...]
```

Minimales Beispiel:

```bash
python blurry-light/examples/CLI/main.py /data/images
```

Dieser Aufruf analysiert unterstützte Bilddateien in `/data/images` und schreibt einen CSV-Report namens `blurry_light_report.csv` in das aktuelle Verzeichnis.

## CLI-Optionen

### Positionsargumente

#### `inputs`
Ein oder mehrere Bildpfade oder Verzeichnisse, die analysiert werden sollen.

Beispiel:

```bash
python blurry-light/examples/CLI/main.py bild1.jpg bild2.png ./eingang
```

### Allgemeine Ausführungsoptionen

#### `-r`, `--recursive`
Durchsucht Verzeichnisse rekursiv.

```bash
python blurry-light/examples/CLI/main.py --recursive ./archiv
```

#### `-o`, `--output-dir`
Legt das Ausgabeverzeichnis für den Bericht fest.

```bash
python blurry-light/examples/CLI/main.py -o ./reports ./bilder
```

#### `-n`, `--output-name`
Legt den Dateinamen des Reports ohne Endung fest.

```bash
python blurry-light/examples/CLI/main.py -n qs_lauf_2026_03_18 ./bilder
```

#### `-f`, `--format`
Wählt das Exportformat. Unterstützt werden:

- `csv`
- `xlsx`

```bash
python blurry-light/examples/CLI/main.py -f xlsx ./bilder
```

### Auswahl der Spalten

#### `--columns`
Beschränkt die berechneten und exportierten Spalten auf eine Teilmenge. Das kann die Laufzeit deutlich verkürzen, wenn nur wenige Metriken benötigt werden.

Verfügbare Werte:

- `filename`
- `file_size`
- `image_dimensions`
- `color_spectrum`
- `mime_type_short`
- `mime_type_full`
- `exif`
- `xmp`
- `iptc`
- `blurriness`
- `page_empty`
- `image_noise`
- `perspective_distortion`
- `hashes`

Beispiel:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename image_dimensions blurriness hashes \
  ./bilder
```

### Hash-Konfiguration

#### `--hashes`
Legt fest, welche Hash-Verfahren berechnet werden, wenn die Spalte `hashes` aktiv ist.

Verfügbare Werte:

- `MD5`
- `SHA1`
- `SHA224`
- `SHA256`
- `SHA384`
- `SHA512`
- `BLAKE2B`
- `BLAKE2S`
- `SHA3 224`
- `SHA3 256`
- `SHA3 384`
- `SHA3 512`
- `SHAKE128`
- `SHAKE256`
- `PHASH`

Beispiel:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename hashes \
  --hashes SHA256 SHA512 PHASH \
  ./bilder
```

### Optionen zur Unschärfeerkennung

#### `--blur-threshold`
Schwellwert für `detect_blurryness()`. Niedrigere Werte machen die Bewertung weniger streng, höhere Werte strenger.

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename blurriness \
  --blur-threshold 150 \
  ./scans
```

#### `--include-focus-measure`
Ergänzt in der JSON-Ausgabe der Spalte `blurriness` den Rohwert für das Fokusmaß.

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename blurriness \
  --include-focus-measure \
  ./scans
```

### Optionen zur Erkennung leerer Seiten

#### `--empty-focus-threshold`
Fokusschwelle für die Leerseitenerkennung.

#### `--empty-color-threshold`
Standardabweichungs-Schwelle für die Leerseitenerkennung.

Beispiel:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename page_empty \
  --empty-focus-threshold 4 \
  --empty-color-threshold 0.8 \
  ./seiten
```

### Optionen zum Farbspektrum

#### `--spectrum-thumb-size`
Thumbnail-Größe für die Farbanalyse.

#### `--spectrum-mse-cutoff`
MSE-Grenzwert zur Unterscheidung zwischen Graustufen und Farbe.

#### `--disable-color-bias-adjustment`
Deaktiviert die interne Korrektur eines Farbstichs bei der Spektrumsanalyse.

Beispiel:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename color_spectrum \
  --spectrum-thumb-size 64 \
  --spectrum-mse-cutoff 18 \
  ./bilder
```

### Optionen für perspektivische Verzerrung

#### `--keystone-threshold`
Schwellwert für die Erkennung einer Keystone-/Trapezverzerrung.

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename perspective_distortion \
  --keystone-threshold 0.05 \
  ./aufnahmen
```

### Optionen für perzeptuelle Hashes

#### `--phash-size`
Steuert die Matrixgröße des pHash.

#### `--phash-highfreq-factor`
Steuert den Hochfrequenzfaktor der pHash-Berechnung.

Beispiel:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename hashes \
  --hashes PHASH \
  --phash-size 16 \
  --phash-highfreq-factor 8 \
  ./bilder
```

## Unterstützte Eingabeformate

Die CLI akzeptiert Dateien mit folgenden Endungen:

- `.bmp`
- `.dib`
- `.gif`
- `.heic`
- `.heif`
- `.jfif`
- `.jpeg`
- `.jpg`
- `.png`
- `.tif`
- `.tiff`
- `.webp`

Dateien mit nicht unterstützten Endungen werden übersprungen. Fehlende Pfade werden ebenfalls ausgelassen und auf `stderr` gemeldet.

## Verfügbare Berichtsspalten

Die Überschriften im Export unterscheiden sich teilweise von den internen CLI-Bezeichnern.

| CLI-Spalte | Ausgabeüberschrift | Bedeutung |
|---|---|---|
| `filename` | `Filename` | Dateiname der analysierten Datei |
| `file_size` | `Storage Size` | Menschenlesbare Dateigröße |
| `image_dimensions` | `Image Size` | Breite × Höhe |
| `color_spectrum` | `Color Spectrum` | Einordnung als Farbe / Graustufen |
| `mime_type_short` | `MIME Type Short` | Kurzer MIME-Typ wie `image/jpeg` |
| `mime_type_full` | `MIME Type Full` | Ausführliche MIME-Beschreibung |
| `exif` | `EXIF` | EXIF-Metadaten als JSON |
| `xmp` | `XMP` | XMP-Metadaten als JSON |
| `iptc` | `IPTC` | IPTC-Metadaten als JSON |
| `blurriness` | `Blurriness` | Ergebnis der Unschärfeprüfung als JSON |
| `page_empty` | `Page Empty` | Ergebnis der Leerseitenerkennung als JSON |
| `image_noise` | `Image Noise` | Rauschschätzung als JSON |
| `perspective_distortion` | `Perspective Distortion` | Perspektiv-/Keystone-Analyse als JSON |
| `hashes` | `Hash Values` | Ausgewählte Hashes als JSON |

Wenn eine einzelne Metrik für eine Datei fehlschlägt, bricht die CLI den gesamten Lauf nicht ab. Stattdessen wird in die betroffene Zelle ein Wert wie `ERROR: ...` geschrieben.

## Beispiele

### 1. Ein einzelnes Bild analysieren

```bash
python blurry-light/examples/CLI/main.py ./beispiele/rechnung.jpg
```

### 2. Verzeichnis rekursiv analysieren und CSV schreiben

```bash
python blurry-light/examples/CLI/main.py \
  --recursive \
  --output-dir ./reports \
  --output-name archiv_scan \
  --format csv \
  ./dataset
```

### 3. XLSX-Report mit ausgewählten Spalten erzeugen

```bash
python blurry-light/examples/CLI/main.py \
  --format xlsx \
  --output-dir ./reports \
  --output-name qualitaets_dashboard \
  --columns filename file_size image_dimensions blurriness page_empty hashes \
  ./dataset
```

### 4. Fokus auf Unschärfeerkennung bei Dokumentenscans

```bash
python blurry-light/examples/CLI/main.py \
  --recursive \
  --columns filename blurriness \
  --blur-threshold 120 \
  --include-focus-measure \
  ./dokumentenscans
```

### 5. Wahrscheinlich leere Seiten in Scan-Batches erkennen

```bash
python blurry-light/examples/CLI/main.py \
  --recursive \
  --columns filename page_empty \
  --empty-focus-threshold 5 \
  --empty-color-threshold 1 \
  ./scanjob
```

### 6. Nur Hashes für Fixity-Workflows berechnen

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename hashes \
  --hashes MD5 SHA256 SHA512 BLAKE2B PHASH \
  ./preservation-master
```

### 7. Einzeldateien und Verzeichnisse kombinieren

```bash
python blurry-light/examples/CLI/main.py \
  ./beispiele/a.jpg \
  ./beispiele/b.png \
  ./eingangsbatch
```

## Docker-Nutzung

In diesem Verzeichnis liegt ein `Dockerfile`, mit dem die CLI in einem Container inklusive der nötigen Python- und Systemabhängigkeiten ausgeführt werden kann.

### Image bauen

Diesen Befehl vom Repository-Root aus ausführen:

```bash
docker build -f blurry-light/examples/CLI/Dockerfile -t blurry-light-cli .
```

### Container starten

Das folgende Beispiel bindet lokale Ein- und Ausgabeverzeichnisse ein:

```bash
docker run --rm \
  -v "$(pwd)/data:/data" \
  -v "$(pwd)/reports:/reports" \
  blurry-light-cli \
  --recursive \
  --output-dir /reports \
  --output-name docker_lauf \
  /data
```

### Mit XLSX-Export ausführen

```bash
docker run --rm \
  -v "$(pwd)/data:/data" \
  -v "$(pwd)/reports:/reports" \
  blurry-light-cli \
  --format xlsx \
  --output-dir /reports \
  --columns filename image_dimensions blurriness hashes \
  /data
```

### Standard-Entrypoint überschreiben

Das Container-Image verwendet die CLI bereits als Entrypoint. Deshalb müssen nach dem Image-Namen nur noch die eigentlichen CLI-Argumente angegeben werden.

## Ausgabe und Report-Dateien

Bei erfolgreicher Ausführung gibt das Programm zwei Statuszeilen aus:

- wie viele Dateien analysiert wurden,
- wohin der Report geschrieben wurde.

Typisches Beispiel:

```text
Analyzed 42 file(s).
Report written to: /reports/blurry_light_report.csv
```

CSV-Dateien sind besonders praktisch für Shell-Tools, Automatisierung und schnelle Tabellenprüfung. XLSX-Dateien eignen sich gut für Office-Workflows und manuelle Sichtung.

## Typische Einsatzszenarien

### Qualitätssicherung bei der Digitalisierung
Mit `blurriness`, `page_empty` und `perspective_distortion` lassen sich problematische Aufnahmen vor dem Ingest identifizieren.

### Archivische Integritäts- und Technikprüfung
Mit `hashes`, `mime_type_short`, `mime_type_full`, `image_dimensions` und Metadatenfeldern lassen sich technische Profile und Fixity-Informationen erzeugen.

### Voranalyse vor dem Ingest
Durch eine reduzierte Spaltenauswahl können große Bildmengen schnell klassifiziert werden, um gezielt nur auffällige Dateien manuell nachzuprüfen.

## Fehlerbehebung

### `ImportError: libGL.so.1: cannot open shared object file`
Das notwendige Systempaket fehlt. In der Regel hilft:

```bash
apt-get update && apt-get install -y libgl1 libglib2.0-0
```

### Probleme mit `python-magic` oder MIME-Erkennung
Stelle sicher, dass `libmagic1` in der Laufzeitumgebung installiert ist.

### Es wurden keine Dateien analysiert
Mögliche Ursachen:

- die angegebenen Pfade existieren nicht,
- im Verzeichnis liegen keine unterstützten Dateiendungen,
- es wäre eine rekursive Suche nötig gewesen, aber `--recursive` wurde nicht gesetzt.

### XLSX-Export schlägt fehl
Prüfe, ob `openpyxl` installiert ist. Andernfalls verwende `--format csv`.

### Einzelne Zellen enthalten `ERROR: ...`
Die CLI behandelt Fehler dateiweise und läuft weiter. Das bedeutet: Der Batch wurde fortgesetzt, aber eine bestimmte Metrik ist für eine konkrete Datei fehlgeschlagen. In diesem Fall lohnt sich ein erneuter Lauf mit weniger Spalten, um die Ursache gezielt einzugrenzen.
