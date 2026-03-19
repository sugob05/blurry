# blurry-light CLI

This directory contains a command-line example for the `blurry-light` image analysis toolkit. The script analyzes one or more image files or complete directories and exports the collected results as a tabular report in CSV or XLSX format.

The CLI is especially useful when you want to:

- inspect many images in a single batch,
- detect blur, empty pages, noise, or perspective distortion,
- extract technical metadata such as dimensions, MIME types, EXIF/XMP/IPTC metadata,
- calculate cryptographic hashes and perceptual hashes,
- generate machine-readable reports for quality control, archiving, or ingestion workflows.

## Contents

- [Overview](#overview)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Installation and local execution](#installation-and-local-execution)
- [Basic usage](#basic-usage)
- [CLI options](#cli-options)
- [Supported input formats](#supported-input-formats)
- [Available report columns](#available-report-columns)
- [Examples](#examples)
- [Docker usage](#docker-usage)
- [Output and report files](#output-and-report-files)
- [Typical use cases](#typical-use-cases)
- [Troubleshooting](#troubleshooting)

## Overview

The entry point is `main.py`. It accepts one or more input paths. Each input may be:

- a single image file,
- a directory,
- a mixture of files and directories.

The script resolves all supported image files, optionally searches recursively, computes the selected metrics, and writes the result table into the chosen output directory.

By default, the CLI:

- scans only the provided directory level unless `--recursive` is set,
- writes a CSV report,
- names the output file `blurry_light_report.csv`,
- includes all predefined report columns,
- computes `MD5`, `SHA256`, and `PHASH` if the `hashes` column is enabled.

## Project structure

```text
blurry-light/examples/CLI/
├── __init__.py
├── main.py
├── README.md
├── README.de.md
└── Dockerfile
```

The CLI imports the actual library implementation from `blurry-light/lib/blurry/blurry_light.py` by adding the project’s `lib` directory to `sys.path` at runtime.

## Requirements

### Python dependencies

The CLI relies on the dependencies declared in `blurry-light/requirements.txt`. Important packages include:

- `opencv-python`
- `opencv-contrib-python`
- `numpy`
- `pillow`
- `python-magic`
- `pandas`
- `openpyxl`

### System dependencies

Depending on the environment, OpenCV and MIME detection also require operating system packages. On Debian/Ubuntu-like systems, the following packages are commonly needed:

```bash
apt-get update && apt-get install -y \
  libgl1 \
  libglib2.0-0 \
  libmagic1
```

If `openpyxl` is not available, XLSX export will not work. CSV export remains the simpler and more portable option.

## Installation and local execution

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r blurry-light/requirements.txt
```

After that, run the CLI from the repository root:

```bash
python blurry-light/examples/CLI/main.py --help
```

## Basic usage

General syntax:

```bash
python blurry-light/examples/CLI/main.py [OPTIONS] INPUT [INPUT ...]
```

Minimal example:

```bash
python blurry-light/examples/CLI/main.py /data/images
```

This command analyzes supported image files inside `/data/images` and writes a CSV report named `blurry_light_report.csv` into the current directory.

## CLI options

### Positional arguments

#### `inputs`
One or more image files or directories to analyze.

Example:

```bash
python blurry-light/examples/CLI/main.py image1.jpg image2.png ./incoming
```

### General execution options

#### `-r`, `--recursive`
Recursively scans directories for images.

```bash
python blurry-light/examples/CLI/main.py --recursive ./archive
```

#### `-o`, `--output-dir`
Defines the directory where the report file is written.

```bash
python blurry-light/examples/CLI/main.py -o ./reports ./images
```

#### `-n`, `--output-name`
Sets the report filename without file extension.

```bash
python blurry-light/examples/CLI/main.py -n qc_run_2026_03_18 ./images
```

#### `-f`, `--format`
Chooses the export format. Supported values:

- `csv`
- `xlsx`

```bash
python blurry-light/examples/CLI/main.py -f xlsx ./images
```

### Column selection

#### `--columns`
Restricts the computed and exported columns to a subset. This can significantly reduce runtime if you only need a few metrics.

Available values:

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

Example:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename image_dimensions blurriness hashes \
  ./images
```

### Hash configuration

#### `--hashes`
Defines which hash algorithms are calculated when the `hashes` column is enabled.

Available values:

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

Example:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename hashes \
  --hashes SHA256 SHA512 PHASH \
  ./images
```

### Blur detection options

#### `--blur-threshold`
Threshold passed to `detect_blurryness()`. Lower values make the blur classification less strict; higher values make it stricter.

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename blurriness \
  --blur-threshold 150 \
  ./scans
```

#### `--include-focus-measure`
Includes the raw focus metric in the JSON output of the `blurriness` column.

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename blurriness \
  --include-focus-measure \
  ./scans
```

### Empty-page detection options

#### `--empty-focus-threshold`
Focus threshold used by empty-page detection.

#### `--empty-color-threshold`
Standard deviation threshold used by empty-page detection.

Example:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename page_empty \
  --empty-focus-threshold 4 \
  --empty-color-threshold 0.8 \
  ./pages
```

### Color spectrum options

#### `--spectrum-thumb-size`
Thumbnail size used for color analysis.

#### `--spectrum-mse-cutoff`
Mean squared error cutoff used to distinguish grayscale from color.

#### `--disable-color-bias-adjustment`
Disables the internal color-bias adjustment during spectrum estimation.

Example:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename color_spectrum \
  --spectrum-thumb-size 64 \
  --spectrum-mse-cutoff 18 \
  ./images
```

### Perspective distortion options

#### `--keystone-threshold`
Threshold for keystone distortion detection.

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename perspective_distortion \
  --keystone-threshold 0.05 \
  ./captures
```

### Perceptual hash options

#### `--phash-size`
Controls the pHash matrix size.

#### `--phash-highfreq-factor`
Controls the high-frequency factor of the pHash calculation.

Example:

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename hashes \
  --hashes PHASH \
  --phash-size 16 \
  --phash-highfreq-factor 8 \
  ./images
```

## Supported input formats

The CLI accepts files with these suffixes:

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

Files with unsupported suffixes are skipped. Missing paths are also skipped with a message on stderr.

## Available report columns

The output column headers differ slightly from the internal option names.

| CLI column key | Output header | Description |
|---|---|---|
| `filename` | `Filename` | Basename of the analyzed file |
| `file_size` | `Storage Size` | Human-readable file size |
| `image_dimensions` | `Image Size` | Width × height |
| `color_spectrum` | `Color Spectrum` | Color / grayscale classification |
| `mime_type_short` | `MIME Type Short` | Short MIME type such as `image/jpeg` |
| `mime_type_full` | `MIME Type Full` | Verbose MIME description |
| `exif` | `EXIF` | EXIF metadata as JSON |
| `xmp` | `XMP` | XMP metadata as JSON |
| `iptc` | `IPTC` | IPTC metadata as JSON |
| `blurriness` | `Blurriness` | Blur result as JSON |
| `page_empty` | `Page Empty` | Empty-page result as JSON |
| `image_noise` | `Image Noise` | Noise estimate as JSON |
| `perspective_distortion` | `Perspective Distortion` | Keystone detection as JSON |
| `hashes` | `Hash Values` | Selected hashes as JSON |

If a metric fails for a given file, the CLI inserts a string such as `ERROR: ...` into the affected cell instead of aborting the complete batch.

## Examples

### 1. Analyze a single image

```bash
python blurry-light/examples/CLI/main.py ./samples/invoice.jpg
```

### 2. Analyze a directory recursively and write CSV output

```bash
python blurry-light/examples/CLI/main.py \
  --recursive \
  --output-dir ./reports \
  --output-name archive_scan \
  --format csv \
  ./dataset
```

### 3. Generate an XLSX report with selected columns only

```bash
python blurry-light/examples/CLI/main.py \
  --format xlsx \
  --output-dir ./reports \
  --output-name quality_dashboard \
  --columns filename file_size image_dimensions blurriness page_empty hashes \
  ./dataset
```

### 4. Focus on blur detection for document scans

```bash
python blurry-light/examples/CLI/main.py \
  --recursive \
  --columns filename blurriness \
  --blur-threshold 120 \
  --include-focus-measure \
  ./document-scans
```

### 5. Detect likely blank pages in scan batches

```bash
python blurry-light/examples/CLI/main.py \
  --recursive \
  --columns filename page_empty \
  --empty-focus-threshold 5 \
  --empty-color-threshold 1 \
  ./scan-job
```

### 6. Calculate only hashes for fixity workflows

```bash
python blurry-light/examples/CLI/main.py \
  --columns filename hashes \
  --hashes MD5 SHA256 SHA512 BLAKE2B PHASH \
  ./preservation-master
```

### 7. Mix explicit files and directories

```bash
python blurry-light/examples/CLI/main.py \
  ./samples/a.jpg \
  ./samples/b.png \
  ./incoming-batch
```

## Docker usage

A `Dockerfile` is included in this directory so the CLI can run inside a container with the required Python and system packages.

### Build the image

Run this from the repository root:

```bash
docker build -f blurry-light/examples/CLI/Dockerfile -t blurry-light-cli .
```

### Run the container

The following example mounts local input and output directories:

```bash
docker run --rm \
  -v "$(pwd)/data:/data" \
  -v "$(pwd)/reports:/reports" \
  blurry-light-cli \
  --recursive \
  --output-dir /reports \
  --output-name docker_run \
  /data
```

### Run with XLSX export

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

### Override the default command

The container uses the CLI as its default entrypoint. Therefore, you only need to pass CLI arguments after the image name.

## Output and report files

The tool prints two status lines on successful completion:

- how many files were analyzed,
- where the report was written.

Typical example:

```text
Analyzed 42 file(s).
Report written to: /reports/blurry_light_report.csv
```

CSV reports are easy to inspect with shell tools and spreadsheets. XLSX reports are more convenient for office-style handover and manual review.

## Typical use cases

### Quality control for digitization
Use `blurriness`, `page_empty`, and `perspective_distortion` to identify poor captures before ingest.

### Archival fixity and technical profiling
Use `hashes`, `mime_type_short`, `mime_type_full`, `image_dimensions`, and metadata fields for packaging or verification workflows.

### Pre-ingest triage
Use a limited column set to quickly classify large image batches and decide which assets need closer manual inspection.

## Troubleshooting

### `ImportError: libGL.so.1: cannot open shared object file`
Install the required OS package, usually:

```bash
apt-get update && apt-get install -y libgl1 libglib2.0-0
```

### `python-magic` or MIME detection problems
Ensure `libmagic1` is installed in the environment.

### No files were analyzed
Possible reasons:

- the input paths do not exist,
- the directory contains no supported file suffixes,
- recursive scanning was needed but `--recursive` was not set.

### XLSX export fails
Make sure `openpyxl` is installed. Otherwise, switch to `--format csv`.

### Some report cells contain `ERROR: ...`
The CLI handles per-file errors gracefully. This means the batch continued, but a specific metric failed for one file. Review the affected cell and, if needed, rerun with fewer columns to isolate the problem.
