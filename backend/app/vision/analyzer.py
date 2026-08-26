"""
CropDamageAnalyzer
===================

A modular computer-vision interface for estimating VISIBLE crop damage
severity from a single uploaded image.

MODEL CARD (see docs/architecture.md for full detail)
-------------------------------------------------------
Model name : AgriClaim Heuristic Colour-Severity Estimator (fallback)
Source     : Implemented locally in this project (no external download).
Purpose    : Provide a deterministic, explainable estimate of visible crop
             stress/damage from RGB pixel statistics when no internet-
             connected deep-learning model is available in the runtime
             environment (this sandbox has no access to model hubs such as
             huggingface.co - only pypi/npm registries are reachable).
Input      : RGB image (JPG/PNG), any resolution (resized internally to
             256x256 for consistent statistics).
Output     : - estimated_severity_percent (0-100)
             - confidence (0-1)
             - detected_symptoms (list of strings)
             - method used ("heuristic-colour-analysis")
Limitations: - This is NOT a trained deep-learning classifier. It cannot
               diagnose specific diseases or determine "official" crop loss.
             - It reasons only from colour/texture proxies (browning,
               yellowing, water-sheen, dark patches) which correlate with,
               but do not prove, particular causes of damage.
             - The architecture below defines a swappable interface
               (CropDamageAnalyzer) so a real trained model (e.g. a
               fine-tuned ResNet/EfficientNet leaf-disease classifier) can
               be dropped in later by implementing `predict()` the same way.

To plug in a real model later:
  1. Implement a new class that subclasses `BaseCropDamageAnalyzer`.
  2. Implement `predict(image: PIL.Image.Image) -> VisionResult`.
  3. Point `get_analyzer()` at your new class.
No other part of the application needs to change.
"""
from __future__ import annotations

import io
import os
from dataclasses import dataclass, field
from typing import List

import numpy as np
from PIL import Image, UnidentifiedImageError

from app.config import settings


class ImageValidationError(Exception):
    pass


@dataclass
class VisionResult:
    estimated_severity_percent: float
    confidence: float
    detected_symptoms: List[str] = field(default_factory=list)
    possible_cause: str = ""
    method: str = "heuristic-colour-analysis"
    notes: str = ("Estimated VISIBLE damage severity from image analysis. "
                   "This is an AI estimate, NOT an official crop-loss assessment.")


class BaseCropDamageAnalyzer:
    """Abstract interface — swap in a real trained model by subclassing this."""

    def validate(self, file_bytes: bytes, filename: str) -> Image.Image:
        raise NotImplementedError

    def preprocess(self, image: Image.Image) -> np.ndarray:
        raise NotImplementedError

    def predict(self, image: Image.Image) -> VisionResult:
        raise NotImplementedError


class CropDamageAnalyzer(BaseCropDamageAnalyzer):
    """Heuristic fallback implementation. See module docstring for model card."""

    TARGET_SIZE = (256, 256)

    def validate(self, file_bytes: bytes, filename: str) -> Image.Image:
        ext = os.path.splitext(filename.lower())[1]
        if ext not in settings.ALLOWED_IMAGE_EXT:
            raise ImageValidationError(
                f"Unsupported file extension '{ext}'. Allowed: {sorted(settings.ALLOWED_IMAGE_EXT)}"
            )
        if len(file_bytes) == 0:
            raise ImageValidationError("Uploaded image file is empty.")
        if len(file_bytes) > settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise ImageValidationError(
                f"Image exceeds max allowed size of {settings.MAX_UPLOAD_MB} MB."
            )
        try:
            image = Image.open(io.BytesIO(file_bytes))
            image.verify()  # verify it's a real image
            # re-open because verify() closes the file pointer state
            image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        except (UnidentifiedImageError, OSError) as e:
            raise ImageValidationError(f"Could not read image file: {e}")
        return image

    def preprocess(self, image: Image.Image) -> np.ndarray:
        resized = image.resize(self.TARGET_SIZE)
        arr = np.asarray(resized).astype(np.float32) / 255.0
        return arr

    def _severity_from_stats(self, arr: np.ndarray):
        r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]

        # Healthy vegetation tends to be green-dominant.
        green_dominant = (g > r) & (g > b)
        green_ratio = float(np.mean(green_dominant))

        # Browning / dead tissue: r and g close, b low, overall mid-dark.
        brownish = (np.abs(r - g) < 0.18) & (b < 0.45) & ((r + g) / 2 > 0.2) & ((r + g) / 2 < 0.65)
        brown_ratio = float(np.mean(brownish))

        # Yellowing (chlorosis / nutrient stress / drought): high r,g, low b.
        yellowish = (r > 0.5) & (g > 0.5) & (b < 0.45) & (np.abs(r - g) < 0.15)
        yellow_ratio = float(np.mean(yellowish))

        # Water sheen / waterlogging proxy: bright, low-saturation patches (greyish/blue tint).
        brightness = (r + g + b) / 3
        saturation = (np.max(arr, axis=-1) - np.min(arr, axis=-1))
        water_sheen = (brightness > 0.55) & (saturation < 0.12)
        water_ratio = float(np.mean(water_sheen))

        # Dark/necrotic patches (rot, blight).
        dark_patches = brightness < 0.18
        dark_ratio = float(np.mean(dark_patches))

        damage_ratio = min(1.0, brown_ratio + 0.6 * yellow_ratio + 0.5 * water_ratio + 0.7 * dark_ratio)
        severity_percent = round(float(np.clip(damage_ratio * 100 * 1.15, 0, 100)), 1)

        # Confidence heuristic: higher when signals agree and image has enough
        # vegetation-like content to begin with (green_ratio not near zero and not saturated at 1).
        signal_strength = brown_ratio + yellow_ratio + water_ratio + dark_ratio
        confidence = float(np.clip(0.35 + 0.5 * min(signal_strength, 1.0) + 0.15 * (green_ratio > 0.05), 0.3, 0.9))
        confidence = round(confidence, 2)

        symptoms = []
        if brown_ratio > 0.08:
            symptoms.append("Browning / drying patches consistent with tissue stress")
        if yellow_ratio > 0.08:
            symptoms.append("Yellowing consistent with chlorosis, nutrient deficiency, or drought stress")
        if water_ratio > 0.08:
            symptoms.append("Water sheen / waterlogging-like surface pattern detected")
        if dark_ratio > 0.05:
            symptoms.append("Dark/necrotic patches possibly indicating rot or blight")
        if not symptoms:
            symptoms.append("No strong visible stress signals detected; crop appears largely green/healthy in this image")

        possible_cause = "Insufficient visual signal to suggest a specific cause."
        if water_ratio > 0.08 and (brown_ratio > 0.05 or dark_ratio > 0.03):
            possible_cause = "Pattern is consistent with flood/waterlogging-related damage."
        elif yellow_ratio > 0.1 and brown_ratio < 0.08:
            possible_cause = "Pattern is consistent with drought stress or nutrient deficiency."
        elif brown_ratio > 0.15:
            possible_cause = "Pattern is consistent with disease, pest damage, or advanced dehydration."
        elif dark_ratio > 0.08:
            possible_cause = "Pattern is consistent with rot, blight, or severe necrosis."

        return severity_percent, confidence, symptoms, possible_cause

    def predict(self, image: Image.Image) -> VisionResult:
        arr = self.preprocess(image)
        severity, confidence, symptoms, cause = self._severity_from_stats(arr)
        return VisionResult(
            estimated_severity_percent=severity,
            confidence=confidence,
            detected_symptoms=symptoms,
            possible_cause=cause,
        )


_analyzer_instance: BaseCropDamageAnalyzer | None = None


def get_analyzer() -> BaseCropDamageAnalyzer:
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = CropDamageAnalyzer()
    return _analyzer_instance
