"""Command-line interface for generating blurry-light image analysis reports.

This module exposes the functions from ``blurry_light.py`` through a CLI that can
process individual files and directories, optionally recursively, and export the
results as CSV or XLSX.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd


##Import Path for blurry
import sys
sys.path.append('../../lib/blurry')
import blurry_light

DEFAULT_COLUMNS = [
    "filename",
    "file_size",
    "image_dimensions",
    "color_spectrum",
    "mime_type_short",
    "mime_type_full",
    "exif",
    "xmp",
    "iptc",
    "blurriness",
    "page_empty",
    "image_noise",
    "perspective_distortion",
    "hashes",
]

AVAILABLE_HASHES = [
    "MD5",
    "SHA1",
    "SHA224",
    "SHA256",
    "SHA384",
    "SHA512",
    "BLAKE2B",
    "BLAKE2S",
    "SHA3 224",
    "SHA3 256",
    "SHA3 384",
    "SHA3 512",
    "SHAKE128",
    "SHAKE256",
    "PHASH",
]

SUPPORTED_SUFFIXES = {
    ".bmp",
    ".dib",
    ".gif",
    ".heic",
    ".heif",
    ".jfif",
    ".jpeg",
    ".jpg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}

COLUMN_COMPUTERS: dict[str, Callable[[Path, argparse.Namespace], object]] = {}


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for the report generator."""
    parser = argparse.ArgumentParser(
        description=(
            "Analyze images with blurry-light and export the selected metrics as "
            "CSV or XLSX."
        )
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="One or more image files or directories to analyze.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Recursively scan directories for image files.",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default=".",
        help="Directory where the report file will be written.",
    )
    parser.add_argument(
        "-n",
        "--output-name",
        default="blurry_light_report",
        help="Base name of the output file without extension.",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=["csv", "xlsx"],
        default="csv",
        help="Export format for the result table.",
    )
    parser.add_argument(
        "--columns",
        nargs="+",
        choices=DEFAULT_COLUMNS,
        default=DEFAULT_COLUMNS,
        help="Subset of columns to calculate and export.",
    )
    parser.add_argument(
        "--hashes",
        nargs="+",
        choices=AVAILABLE_HASHES,
        default=["MD5", "SHA256", "PHASH"],
        help="Hash algorithms to calculate when the hashes column is enabled.",
    )
    parser.add_argument(
        "--blur-threshold",
        type=float,
        default=100.0,
        help="Threshold used by blurry_light.detect_blurryness().",
    )
    parser.add_argument(
        "--include-focus-measure",
        action="store_true",
        help="Include the raw focus measure in the blurriness column.",
    )
    parser.add_argument(
        "--empty-focus-threshold",
        type=float,
        default=5.0,
        help="Focus threshold used by blurry_light.is_empty_page_check().",
    )
    parser.add_argument(
        "--empty-color-threshold",
        type=float,
        default=1.0,
        help="Color deviation threshold used by blurry_light.is_empty_page_check().",
    )
    parser.add_argument(
        "--spectrum-thumb-size",
        type=int,
        default=40,
        help="Thumbnail size used for the color spectrum estimation.",
    )
    parser.add_argument(
        "--spectrum-mse-cutoff",
        type=float,
        default=22.0,
        help="MSE cutoff used by blurry_light.get_color_spectrum().",
    )
    parser.add_argument(
        "--disable-color-bias-adjustment",
        action="store_true",
        help="Disable color bias adjustment during color spectrum analysis.",
    )
    parser.add_argument(
        "--keystone-threshold",
        type=float,
        default=0.08,
        help="Threshold used by blurry_light.detect_keystone_distortion().",
    )
    parser.add_argument(
        "--phash-size",
        type=int,
        default=8,
        help="Hash matrix size used when PHASH is requested.",
    )
    parser.add_argument(
        "--phash-highfreq-factor",
        type=int,
        default=4,
        help="High-frequency factor used when PHASH is requested.",
    )
    return parser.parse_args()


def discover_input_files(input_paths: Iterable[str], recursive: bool) -> list[Path]:
    """Resolve all input files from a mixture of file and directory arguments."""
    discovered_files: list[Path] = []

    for raw_path in input_paths:
        path = Path(raw_path).expanduser().resolve()
        if not path.exists():
            print(f"Skipping missing path: {path}", file=sys.stderr)
            continue

        if path.is_file() and is_supported_image(path):
            discovered_files.append(path)
            continue

        if path.is_dir():
            iterator = path.rglob("*") if recursive else path.glob("*")
            for child_path in iterator:
                if child_path.is_file() and is_supported_image(child_path):
                    discovered_files.append(child_path)
            continue

        if path.is_file():
            print(f"Skipping unsupported file type: {path}", file=sys.stderr)

    unique_files = sorted({file_path.resolve() for file_path in discovered_files})
    return unique_files


def is_supported_image(path: Path) -> bool:
    """Return True when the file suffix looks like a supported image format."""
    return path.suffix.lower() in SUPPORTED_SUFFIXES


def open_binary(file_path: Path):
    """Open a file in binary mode for use with the blurry-light functions."""
    return file_path.open("rb")


def compute_filename(file_path: Path, _: argparse.Namespace) -> str:
    """Return the analyzed file name."""
    return file_path.name


def compute_file_size(file_path: Path, _: argparse.Namespace) -> str:
    """Return a human-readable file size."""
    return blurry_light.bytes_to_readable(file_path.stat().st_size)


def compute_image_dimensions(file_path: Path, _: argparse.Namespace) -> str:
    """Return the image dimensions in width x height format."""
    with open_binary(file_path) as image_stream:
        size_info = blurry_light.get_size_of_img(image_stream)
    return f"{size_info['width']} x {size_info['height']}"


def compute_color_spectrum(file_path: Path, args: argparse.Namespace) -> str:
    """Return the detected color spectrum class."""
    with open_binary(file_path) as image_stream:
        spectrum = blurry_light.get_color_spectrum(
            image_stream,
            thumb_size=args.spectrum_thumb_size,
            MSE_cutoff=args.spectrum_mse_cutoff,
            adjust_color_bias=not args.disable_color_bias_adjustment,
        )
    return spectrum.get("spectrum", "unknown")


def compute_mime_type_short(file_path: Path, _: argparse.Namespace) -> str:
    """Return the short MIME type."""
    with open_binary(file_path) as image_stream:
        mime_info = blurry_light.get_mimetype(image_stream)
    return mime_info.get("Mime-Type", "")


def compute_mime_type_full(file_path: Path, _: argparse.Namespace) -> str:
    """Return the verbose MIME type description."""
    with open_binary(file_path) as image_stream:
        mime_info = blurry_light.get_mimetype(image_stream)
    return mime_info.get("Mime-Type-Full", "")


def compute_exif(file_path: Path, _: argparse.Namespace) -> str:
    """Return EXIF metadata as a JSON string."""
    with open_binary(file_path) as image_stream:
        exif_data = blurry_light.extract_exif_data(image_stream)
    return json.dumps(exif_data, ensure_ascii=False, default=str)


def compute_xmp(file_path: Path, _: argparse.Namespace) -> str:
    """Return XMP metadata as a JSON string."""
    with open_binary(file_path) as image_stream:
        xmp_data = blurry_light.extract_xmp_data(image_stream)
    return json.dumps(xmp_data, ensure_ascii=False, default=str)


def compute_iptc(file_path: Path, _: argparse.Namespace) -> str:
    """Return IPTC metadata as a JSON string."""
    with open_binary(file_path) as image_stream:
        iptc_data = blurry_light.extract_iptc_data(image_stream)
    return json.dumps(iptc_data, ensure_ascii=False, default=str)


def compute_blurriness(file_path: Path, args: argparse.Namespace) -> str:
    """Return blurriness information as JSON."""
    with open_binary(file_path) as image_stream:
        blur_result = blurry_light.detect_blurryness(
            image_stream,
            threshhold=args.blur_threshold,
            give_focus_measure_back=args.include_focus_measure,
        )
    return json.dumps(blur_result, ensure_ascii=False, default=str)


def compute_page_empty(file_path: Path, args: argparse.Namespace) -> str:
    """Return empty-page detection information as JSON."""
    with open_binary(file_path) as image_stream:
        empty_result = blurry_light.is_empty_page_check(
            image_stream,
            focus_threshold=args.empty_focus_threshold,
            color_threshold=args.empty_color_threshold,
        )
    return json.dumps(empty_result, ensure_ascii=False, default=str)


def compute_image_noise(file_path: Path, _: argparse.Namespace) -> str:
    """Return noise estimation as JSON."""
    with open_binary(file_path) as image_stream:
        noise_result = blurry_light.estimate_noise_level(image_stream)
    return json.dumps(noise_result, ensure_ascii=False, default=str)


def compute_perspective_distortion(file_path: Path, args: argparse.Namespace) -> str:
    """Return keystone distortion analysis as JSON."""
    with open_binary(file_path) as image_stream:
        keystone_result = blurry_light.detect_keystone_distortion(
            image_stream,
            distortion_threshold=args.keystone_threshold,
        )
    return json.dumps(keystone_result, ensure_ascii=False, default=str)


def compute_hashes(file_path: Path, args: argparse.Namespace) -> str:
    """Return the selected hash values as a JSON string."""
    selected_hashes = set(args.hashes)
    hash_output: dict[str, object] = {}

    standard_hashes = selected_hashes - {"PHASH"}
    if standard_hashes:
        with open_binary(file_path) as image_stream:
            all_hashes = blurry_light.calculate_hashes(image_stream)
        for hash_name in args.hashes:
            if hash_name in standard_hashes and hash_name in all_hashes:
                hash_output[hash_name] = all_hashes[hash_name]

    if "PHASH" in selected_hashes:
        with open_binary(file_path) as image_stream:
            phash_result = blurry_light.calculate_phash_from_bitstream(
                image_stream,
                hash_size=args.phash_size,
                highfreq_factor=args.phash_highfreq_factor,
            )
        hash_output["PHASH"] = phash_result

    return json.dumps(hash_output, ensure_ascii=False, default=str)


COLUMN_COMPUTERS.update(
    {
        "filename": compute_filename,
        "file_size": compute_file_size,
        "image_dimensions": compute_image_dimensions,
        "color_spectrum": compute_color_spectrum,
        "mime_type_short": compute_mime_type_short,
        "mime_type_full": compute_mime_type_full,
        "exif": compute_exif,
        "xmp": compute_xmp,
        "iptc": compute_iptc,
        "blurriness": compute_blurriness,
        "page_empty": compute_page_empty,
        "image_noise": compute_image_noise,
        "perspective_distortion": compute_perspective_distortion,
        "hashes": compute_hashes,
    }
)

COLUMN_HEADERS = {
    "filename": "Filename",
    "file_size": "Storage Size",
    "image_dimensions": "Image Size",
    "color_spectrum": "Color Spectrum",
    "mime_type_short": "MIME Type Short",
    "mime_type_full": "MIME Type Full",
    "exif": "EXIF",
    "xmp": "XMP",
    "iptc": "IPTC",
    "blurriness": "Blurriness",
    "page_empty": "Page Empty",
    "image_noise": "Image Noise",
    "perspective_distortion": "Perspective Distortion",
    "hashes": "Hash Values",
}


def build_report_rows(files_to_analyze: list[Path], args: argparse.Namespace) -> list[dict[str, object]]:
    """Build the report rows for all selected files and columns."""
    rows: list[dict[str, object]] = []

    for file_path in files_to_analyze:
        row: dict[str, object] = {}
        for column_name in args.columns:
            try:
                row[COLUMN_HEADERS[column_name]] = COLUMN_COMPUTERS[column_name](file_path, args)
            except Exception as error:  # noqa: BLE001
                row[COLUMN_HEADERS[column_name]] = f"ERROR: {error}"
        rows.append(row)

    return rows


def export_report(rows: list[dict[str, object]], args: argparse.Namespace) -> Path:
    """Export the report rows to the requested file format."""
    output_directory = Path(args.output_dir).expanduser().resolve()
    output_directory.mkdir(parents=True, exist_ok=True)

    output_path = output_directory / f"{args.output_name}.{args.format}"
    dataframe = pd.DataFrame(rows)

    if args.format == "csv":
        dataframe.to_csv(output_path, index=False)
    else:
        dataframe.to_excel(output_path, index=False)

    return output_path


def main() -> int:
    """Run the CLI entrypoint."""
    args = parse_args()
    files_to_analyze = discover_input_files(args.inputs, args.recursive)

    if not files_to_analyze:
        print("No supported image files found in the provided inputs.", file=sys.stderr)
        return 1

    rows = build_report_rows(files_to_analyze, args)
    output_path = export_report(rows, args)

    print(f"Analyzed {len(files_to_analyze)} file(s).")
    print(f"Report written to: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
