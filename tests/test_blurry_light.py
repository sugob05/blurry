from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageFilter


MODULE_PATH = Path(__file__).resolve().parents[1] / "blurry-light.py"


def _load_module():
    if not MODULE_PATH.exists():
        pytest.skip(f"Missing target module: {MODULE_PATH}")

    spec = importlib.util.spec_from_file_location("blurry_light_module", MODULE_PATH)
    if spec is None or spec.loader is None:
        pytest.skip("Unable to load blurry-light.py via importlib")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def blurry_light_module():
    return _load_module()


def _high_detail_image(size: int = 256) -> np.ndarray:
    y, x = np.indices((size, size))
    checker = ((x // 8 + y // 8) % 2 * 255).astype(np.uint8)

    checker[size // 4 : size // 4 + 2, :] = 255
    checker[:, size // 3 : size // 3 + 2] = 0
    return checker


def _blur_image(img: np.ndarray, radius: float = 4.0) -> np.ndarray:
    pil_img = Image.fromarray(img)
    blurred = pil_img.filter(ImageFilter.GaussianBlur(radius=radius))
    return np.array(blurred, dtype=np.uint8)


def _ensure_function(module, name: str):
    if not hasattr(module, name):
        pytest.skip(f"Function '{name}' not found in blurry-light.py")
    return getattr(module, name)


def test_variance_of_laplacian_distinguishes_sharp_and_blurry(blurry_light_module):
    variance_of_laplacian = _ensure_function(blurry_light_module, "variance_of_laplacian")

    sharp = _high_detail_image()
    blurred = _blur_image(sharp)

    sharp_score = variance_of_laplacian(sharp)
    blurred_score = variance_of_laplacian(blurred)

    assert sharp_score > blurred_score


def test_is_blurry_flags_blurred_image(blurry_light_module):
    is_blurry = _ensure_function(blurry_light_module, "is_blurry")

    sharp = _high_detail_image()
    blurred = _blur_image(sharp, radius=6.0)

    assert is_blurry(blurred, threshold=100) is True
    assert is_blurry(sharp, threshold=100) is False


def test_brightness_function_ranks_dark_vs_bright(blurry_light_module):
    brightness_fn = _ensure_function(blurry_light_module, "brightness")

    dark = np.full((64, 64), 10, dtype=np.uint8)
    bright = np.full((64, 64), 240, dtype=np.uint8)

    assert brightness_fn(bright) > brightness_fn(dark)


def test_is_low_light_identifies_dark_frame(blurry_light_module):
    is_low_light = _ensure_function(blurry_light_module, "is_low_light")

    dark = np.full((64, 64), 5, dtype=np.uint8)
    bright = np.full((64, 64), 250, dtype=np.uint8)

    assert is_low_light(dark, threshold=40) is True
    assert is_low_light(bright, threshold=40) is False

