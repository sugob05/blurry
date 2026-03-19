# `blurry_light.py`

Diese README dokumentiert das Modul `blurry_light.py` im Verzeichnis `lib/blurry/`. Das Modul stellt Hilfsfunktionen für Bildanalyse, Metadaten-Auslese, Hashing und einige heuristische Qualitätsprüfungen bereit.

## Allgemeine Hinweise

- Die meisten Funktionen erwarten einen **file-ähnlichen Stream** mit `seek()` und `read()`, zum Beispiel `io.BytesIO` oder eine hochgeladene Datei aus einem Web-Framework.
- Viele Funktionen geben bewusst **einfache Dictionaries** zurück, damit sie in APIs, JSON-Antworten oder Datenpipelines leicht weiterverwendet werden können.
- Das Modul setzt vor Leseoperationen den Stream im Regelfall auf den Anfang zurück.

---

## Interne Hilfsfunktionen

### `_decode_image_from_buffer(image_stream, flags=cv2.IMREAD_COLOR)`
Dekodiert einen Bild-Stream mit OpenCV in ein `numpy.ndarray`. Diese Funktion ist intern nützlich, wenn OpenCV-Operationen wie Kantenerkennung, Laplace-Varianz oder Farbraum-Transformationen benötigt werden.

**Typische Verwendung:**
- Vorbereitung für Blur-Erkennung.
- Vorbereitung für die Analyse leerer Seiten.
- Vorbereitung für Rausch- oder Keystone-Erkennung.

### `_open_pillow_image(image_stream)`
Öffnet einen Stream als Pillow-Bild und lädt die Daten vollständig in den Speicher. Diese Funktion vereinfacht den Zugriff auf Größe, Metadaten, Farbmodus und Seitenanzahl.

---

## Dateigröße und Basisinformationen

### `get_file_size(image_stream)`
Liefert die Python-seitige Objektgröße des übergebenen Dateiobjekts via `sys.getsizeof()`.

**Wichtig:**
Das ist nicht zwingend identisch mit der realen Dateigröße auf dem Datenträger, sondern die Größe des Python-Objekts im Speicher.

### `get_size_of_img(image_stream)`
Liest die Bildgröße aus und gibt ein Dictionary der Form `{"height": ..., "width": ...}` zurück.

**Einsatzfälle:**
- Layout-Analysen
- Orientierungserkennung
- Vorvalidierung vor einer Weiterverarbeitung

### `get_mimetype(image_stream)`
Bestimmt mit `python-magic` den MIME-Type und zusätzlich eine ausführlichere Beschreibung.

**Rückgabe:**
- `Mime-Type`
- `Mime-Type-Full`

---

## Metadaten-Funktionen

### `extract_exif_data(image_stream)`
Extrahiert EXIF-Daten aus einem Bild. Bekannte EXIF-Tag-IDs werden in lesbare Namen übersetzt.

**Beispielhafte Inhalte:**
- Kameramodell
- Erstellungsdatum
- Belichtungszeit
- ISO-Wert
- GPS-Informationen

### `extract_iptc_data(image_stream, all_tags=None)`
Extrahiert IPTC-Metadaten und mappt numerische IPTC-Tags auf sprechende Bezeichner wie `headline`, `city` oder `copyright notice`.

**Hinweis:**
Der Parameter `all_tags` ist aktuell nur aus Kompatibilitätsgründen vorhanden.

### `extract_xmp_data(image_stream)`
Extrahiert XMP-Daten und gibt den enthaltenen `xmpmeta`-Block zurück, sofern vorhanden. Falls das Bild keine XMP-Daten enthält oder Pillow sie nicht lesen kann, wird ein leeres Dictionary zurückgegeben.

---

## Darstellung, Farbigkeit und Seitenstruktur

### `bytes_to_readable(num_bytes, suffix="B")`
Wandelt eine Byte-Anzahl in ein menschenlesbares Format um, zum Beispiel `1.5 MiB` oder `512.0 KiB`.

### `get_color_spectrum(image_stream, thumb_size=40, mse_cutoff=22, adjust_color_bias=True)`
Schätzt anhand einer kompakten Heuristik, ob ein Bild farbig, grau oder schwarz-weiß ist.

**Mögliche Rückgaben:**
- `{"color_spectrum": "color"}`
- `{"color_spectrum": "grayscale"}`
- `{"color_spectrum": "black and white"}`
- `{"color_spectrum": "unknown"}`

**Funktionsweise:**
- Das Bild wird verkleinert.
- Die Kanäle werden statistisch verglichen.
- Eine niedrige Abweichung deutet auf Graustufen hin.

### `get_color_mode(image_stream)`
Gibt den Farbmodus des Bildes zurück, zum Beispiel `RGB`, `RGBA`, `L` oder `CMYK`.

### `get_page_count(image_stream)`
Liefert die Anzahl der Seiten oder Frames. Das ist besonders nützlich für TIFFs, PDFs nach Konvertierung oder animierte Bildformate.

### `detect_alignment_by_pixel(measurements)`
Bestimmt anhand von Höhe und Breite, ob das Bild:
- `vertical`
- `horizontal`
- `square`
ist.

Die Funktion erwartet ein Dictionary im Stil von `get_size_of_img()`.

---

## Schärfe, Leerseiten und Bildqualität

### `variance_of_laplacian(image)`
Berechnet die Varianz des Laplace-Filters. Dieser Wert wird häufig als Schärfemaß verwendet: hohe Werte deuten eher auf ein detailreiches, scharfes Bild hin; niedrige Werte eher auf ein unscharfes.

### `detect_blurryness(image_stream, threshhold=100, give_focus_measure_back=False)`
Prüft, ob ein Bild unscharf ist.

**Rückgabe:**
- Immer: `{"blurry": True/False}`
- Optional zusätzlich: `focus_measure`

**Hinweis:**
Der Parametername `threshhold` wurde aus Rückwärtskompatibilität nicht geändert.

### `is_empty_page_check(image_stream, focus_threshold=5, color_threshold=1)`
Erkennt heuristisch, ob eine Seite weitgehend leer ist.

**Verwendete Kriterien:**
- sehr geringe Laplace-Varianz
- sehr geringe Standardabweichung in den Grauwerten

**Rückgabe:**
- `empty_page`
- `focus_measure`
- `stddev`

### `estimate_noise_level(image_stream)`
Schätzt Luminanz- und Chrominanzrauschen mithilfe eines Hochfrequenz-Residuals nach bilateraler Glättung.

**Rückgabe:**
- `luminance_noise`
- `chrominance_noise`
- `noise_score`

### `detect_keystone_distortion(image_stream, distortion_threshold=0.08)`
Versucht perspektivische Verzerrung einer Seite zu erkennen, etwa wenn ein Dokument trapezförmig fotografiert wurde.

**Rückgabe:**
- `keystone_detected`
- `keystone_score`
- `top_width`
- `bottom_width`

---

## Hashing und Ähnlichkeitsvergleiche

### `calculate_hashes(image_stream)`
Berechnet mehrere kryptografische Hashwerte über den Bildinhalt.

**Enthaltene Verfahren:**
- MD5
- SHA1
- SHA224
- SHA256
- SHA384
- SHA512
- BLAKE2B
- BLAKE2S
- SHA3 224
- SHA3 256
- SHA3 384
- SHA3 512
- SHAKE128
- SHAKE256

**Einsatzfälle:**
- Integritätsprüfung
- Deduplizierung
- schnelle technische Fingerprints

### `calculate_phash_from_bitstream(image_bitstream, hash_size=8, highfreq_factor=4)`
Berechnet einen **perceptual hash (pHash)**. Im Gegensatz zu kryptografischen Hashes ist der pHash darauf ausgelegt, visuell ähnliche Bilder ähnlich zu kodieren.

**Rückgabe:**
- `hash_size`
- `bit_length`
- `phash_bits`
- `phash_hex`

### `compare_phashes_similarity(*phashes)`
Vergleicht zwei oder mehr pHashes und ermittelt Ähnlichkeiten auf Basis der Hamming-Distanz.

**Akzeptierte Eingaben:**
- Bitstrings
- Hex-Strings
- Dictionaries mit `phash_bits`
- Dictionaries mit `phash_hex`

**Rückgabe:**
- `bit_length`
- `pairwise`
- bei zwei Hashes zusätzlich `similarity`
- bei mehr als zwei Hashes zusätzlich `average_similarity`

---

## Dateinamen und Öffnungsprüfung

### `filename_matches_regex(pattern, filename)`
Prüft, ob ein Dateiname zu einem regulären Ausdruck passt.

**Beispielhafte Einsatzfälle:**
- Validierung von Upload-Namen
- Routing in Verarbeitungs-Pipelines
- Filterung nach Dateikonventionen

### `is_image_openable(image_stream)`
Prüft, ob ein Bild mit Pillow geöffnet und verifiziert werden kann.

**Rückgabe:**
- `{"openable": True}` bei erfolgreicher Verifikation
- `{"openable": False}` bei defekten oder inkompatiblen Dateien

---

dul konsistent, gut wartbar und für andere Entwickler leicht verständlich.
