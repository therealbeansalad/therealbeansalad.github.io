"""
tuft_detector.py — Core tuft detection module.

Detects tuft orientation from a BGR camera frame using:
  1. HSV colour segmentation (default: red tufts)
  2. Morphological cleanup to remove noise
  3. Contour detection with aspect-ratio filtering (tufts are elongated)
  4. PCA line fitting to determine tuft axis angle

Tuft angle is reported in degrees from the image horizontal (−90° to +90°).
Positive = tilted right-upward; negative = tilted right-downward.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import cv2
import numpy as np


@dataclass
class TuftDetection:
    """Result for a single detected tuft."""
    angle_deg: float              # Tuft axis angle, degrees from image horizontal
    confidence: float             # Elongation-based confidence [0.0, 1.0]
    centroid: tuple[int, int]     # Pixel centroid (x, y)
    tip: tuple[int, int]          # Estimated tip pixel (end of tuft)
    area: float                   # Contour area in pixels²
    contour: np.ndarray = field(repr=False)  # Raw contour points


# Default HSV ranges for red tufts.
# Red wraps around 180° in OpenCV HSV, so two ranges are needed.
_DEFAULT_CONFIG: dict = {
    "hsv_lower1":       [0,   120,  70],
    "hsv_upper1":       [10,  255, 255],
    "hsv_lower2":       [170, 120,  70],
    "hsv_upper2":       [180, 255, 255],
    "min_area":         80,        # pixels² — filters dust/noise
    "max_area":         60_000,    # pixels² — filters large blobs
    "min_aspect_ratio": 2.5,       # tufts must be elongated
    "max_aspect_ratio": 40.0,      # sanity cap
    "roi": None,                   # Optional [x, y, w, h] crop before processing
}


class TuftDetector:
    """
    Detects tuft orientations from a single BGR video frame.

    Parameters
    ----------
    config : dict, optional
        Override any keys from the default configuration (see _DEFAULT_CONFIG).

    Example
    -------
    >>> detector = TuftDetector()
    >>> detections = detector.detect(frame)
    >>> annotated = detector.draw_detections(frame, detections)
    """

    def __init__(self, config: Optional[dict] = None) -> None:
        self.config = {**_DEFAULT_CONFIG, **(config or {})}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def detect(self, frame: np.ndarray) -> list[TuftDetection]:
        """
        Run the full detection pipeline on one BGR frame.

        Returns a list of TuftDetection objects, sorted by confidence descending.
        Returns an empty list if no valid tufts are found.
        """
        roi_frame, offset = self._apply_roi(frame)
        mask = self._segment(roi_frame)
        contours = self._find_contours(mask)
        detections = []
        for cnt in contours:
            det = self._analyse_contour(cnt, offset)
            if det is not None:
                detections.append(det)
        detections.sort(key=lambda d: d.confidence, reverse=True)
        return detections

    def draw_detections(
        self,
        frame: np.ndarray,
        detections: list[TuftDetection],
    ) -> np.ndarray:
        """Return a copy of *frame* annotated with tuft detections."""
        out = frame.copy()
        for det in detections:
            # Contour outline
            cv2.drawContours(out, [det.contour], -1, (0, 255, 0), 2)
            # Centroid dot
            cv2.circle(out, det.centroid, 5, (0, 0, 255), -1)
            # Orientation line
            length = 45
            rad = np.radians(det.angle_deg)
            x2 = int(det.centroid[0] + length * np.cos(rad))
            y2 = int(det.centroid[1] + length * np.sin(rad))
            cv2.line(out, det.centroid, (x2, y2), (0, 220, 255), 2)
            # Label
            label = f"{det.angle_deg:+.1f}\xb0  c={det.confidence:.2f}"
            cv2.putText(
                out, label,
                (det.centroid[0] + 8, det.centroid[1] - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2,
            )
        return out

    # ------------------------------------------------------------------
    # Pipeline steps
    # ------------------------------------------------------------------

    def _apply_roi(
        self, frame: np.ndarray
    ) -> tuple[np.ndarray, tuple[int, int]]:
        """Crop frame to the configured ROI; return cropped frame and (x, y) offset."""
        roi = self.config["roi"]
        if roi is None:
            return frame, (0, 0)
        x, y, w, h = roi
        return frame[y : y + h, x : x + w], (x, y)

    def _segment(self, frame: np.ndarray) -> np.ndarray:
        """Convert to HSV and threshold for tuft colour; return binary mask."""
        blurred = cv2.GaussianBlur(frame, (5, 5), 0)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

        lo1 = np.array(self.config["hsv_lower1"], dtype=np.uint8)
        hi1 = np.array(self.config["hsv_upper1"], dtype=np.uint8)
        lo2 = np.array(self.config["hsv_lower2"], dtype=np.uint8)
        hi2 = np.array(self.config["hsv_upper2"], dtype=np.uint8)

        mask = cv2.bitwise_or(
            cv2.inRange(hsv, lo1, hi1),
            cv2.inRange(hsv, lo2, hi2),
        )

        # Morphological cleanup: remove noise, then close gaps in tufts
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        return mask

    def _find_contours(self, mask: np.ndarray) -> list[np.ndarray]:
        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        return list(contours)

    def _analyse_contour(
        self,
        contour: np.ndarray,
        offset: tuple[int, int],
    ) -> Optional[TuftDetection]:
        """
        Validate and characterise one contour.

        Returns None if the contour fails area or aspect-ratio filters.
        """
        area = cv2.contourArea(contour)
        if area < self.config["min_area"] or area > self.config["max_area"]:
            return None

        rect = cv2.minAreaRect(contour)
        (_, _), (w, h), _ = rect
        if min(w, h) < 1.0:
            return None
        aspect = max(w, h) / min(w, h)
        if not (self.config["min_aspect_ratio"] <= aspect <= self.config["max_aspect_ratio"]):
            return None

        angle = self._pca_angle(contour)
        if angle is None:
            return None

        # Translate contour points back to full-frame coordinates
        ox, oy = offset
        shifted_contour = contour + np.array([ox, oy])

        # Centroid
        M = cv2.moments(shifted_contour)
        if M["m00"] == 0:
            return None
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])

        # Tip: furthest box corner from centroid
        box = cv2.boxPoints(rect).astype(int) + np.array([[ox, oy]])
        distances = np.linalg.norm(box - np.array([cx, cy]), axis=1)
        tip = tuple(box[int(np.argmax(distances))])

        # Confidence: normalised aspect ratio capped at 1.0
        confidence = min(1.0, (aspect - self.config["min_aspect_ratio"]) / 10.0)

        return TuftDetection(
            angle_deg=angle,
            confidence=confidence,
            centroid=(cx, cy),
            tip=tip,
            area=area,
            contour=shifted_contour,
        )

    @staticmethod
    def _pca_angle(contour: np.ndarray) -> Optional[float]:
        """
        Fit a line to contour points via PCA and return the axis angle in degrees.

        Returns None if there are too few points for a stable fit.
        """
        pts = contour.reshape(-1, 2).astype(np.float32)
        if len(pts) < 5:
            return None
        _, eigenvectors = cv2.PCACompute(pts, mean=None)
        dx, dy = eigenvectors[0]
        # atan2 returns −180° to +180°; normalise to −90° to +90°
        angle = np.degrees(np.arctan2(float(dy), float(dx)))
        if angle < -90.0:
            angle += 180.0
        elif angle > 90.0:
            angle -= 180.0
        return float(angle)
