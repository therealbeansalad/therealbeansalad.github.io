"""
fiducial.py — ArUco marker detection and image-angle rectification.

The fiducial is a printed ArUco marker mounted at a known orientation on the
test surface (e.g., top edge parallel to chord line or freestream direction).

In every frame the pipeline:
  1. Detects the marker and reads its apparent rotation angle in the image
  2. Compares it against the stored reference angle (captured at zero-offset)
  3. Subtracts the delta from all raw tuft angles → rectified angles

This removes errors caused by:
  - Camera repositioning between sessions
  - Slight mount angle variations
  - Non-level camera in wind tunnel or flight

Requires opencv-contrib-python (for cv2.aruco):
    pip install opencv-contrib-python
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

try:
    from cv2 import aruco as _aruco_mod
    _ARUCO_AVAILABLE = True
except ImportError:
    _ARUCO_AVAILABLE = False

logger = logging.getLogger(__name__)


@dataclass
class FiducialResult:
    """Result of a single-frame fiducial detection."""
    marker_id: int               # Detected ArUco marker ID
    angle_deg: float             # Marker rotation angle in image (degrees)
    corners: np.ndarray          # 4×2 corner pixel coordinates
    correction_deg: float        # Angle to subtract from tuft readings (0 if no reference set)
    reference_set: bool          # True if a reference angle has been locked


class FiducialRectifier:
    """
    Detects an ArUco marker and computes an angle correction for tuft readings.

    Parameters
    ----------
    marker_id : int
        The ArUco marker ID to track (default 0). Only this ID is used even if
        multiple markers are visible.
    dict_type : int
        ArUco dictionary constant (default DICT_4X4_50 — small, reliable).
    reference_angle_deg : float, optional
        Pre-set reference angle (degrees). If None, must call set_reference()
        before rectification is applied.

    Usage
    -----
    >>> rectifier = FiducialRectifier(marker_id=0)
    >>> result = rectifier.detect(frame)       # find marker, compute correction
    >>> if result:
    ...     corrected = raw_tuft_angle - result.correction_deg
    """

    def __init__(
        self,
        marker_id: int = 0,
        dict_type: Optional[int] = None,
        reference_angle_deg: Optional[float] = None,
    ) -> None:
        if not _ARUCO_AVAILABLE:
            raise ImportError(
                "cv2.aruco is not available. Install opencv-contrib-python:\n"
                "    pip install opencv-contrib-python"
            )
        self.marker_id = marker_id
        _dict_type = dict_type if dict_type is not None else _aruco_mod.DICT_4X4_50
        aruco_dict = _aruco_mod.getPredefinedDictionary(_dict_type)
        params = _aruco_mod.DetectorParameters()
        self._detector = _aruco_mod.ArucoDetector(aruco_dict, params)
        self._reference_angle: Optional[float] = reference_angle_deg

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def reference_angle(self) -> Optional[float]:
        """The stored reference angle (degrees), or None if not yet set."""
        return self._reference_angle

    @property
    def reference_set(self) -> bool:
        return self._reference_angle is not None

    def detect(self, frame: np.ndarray) -> Optional[FiducialResult]:
        """
        Locate the target ArUco marker in *frame* and return a FiducialResult.

        Returns None if the marker is not detected.

        The correction_deg field is:
          - 0.0 if no reference angle has been set
          - (current_marker_angle − reference_angle) otherwise

        Subtract correction_deg from raw tuft angles to get rectified angles.
        """
        corners, ids, _ = self._detector.detectMarkers(frame)
        if ids is None:
            return None

        for i, mid in enumerate(ids.flatten()):
            if int(mid) != self.marker_id:
                continue
            c = corners[i][0]  # shape (4, 2) — TL, TR, BR, BL
            angle = self._marker_angle(c)
            correction = 0.0
            if self._reference_angle is not None:
                correction = angle - self._reference_angle
            return FiducialResult(
                marker_id=self.marker_id,
                angle_deg=angle,
                corners=c,
                correction_deg=correction,
                reference_set=self._reference_angle is not None,
            )
        return None

    def set_reference(self, frame: np.ndarray) -> bool:
        """
        Detect the marker in *frame* and store its current angle as the
        reference (zero-correction point).

        Returns True if the marker was found and reference was set.
        """
        result = self.detect(frame)
        if result is None:
            logger.warning("Fiducial marker %d not found — reference not set.", self.marker_id)
            return False
        self._reference_angle = result.angle_deg
        logger.info(
            "Fiducial reference set: marker_id=%d  angle=%.2f°",
            self.marker_id, self._reference_angle,
        )
        return True

    def set_reference_angle(self, angle_deg: float) -> None:
        """Manually set the reference angle (e.g., loaded from a config file)."""
        self._reference_angle = float(angle_deg)

    def rectify(
        self, raw_angle_deg: float, frame: np.ndarray
    ) -> tuple[float, bool]:
        """
        Apply fiducial correction to a raw tuft angle.

        Parameters
        ----------
        raw_angle_deg : float
            Uncorrected tuft image angle from TuftDetector.
        frame : np.ndarray
            Current video frame (used for live marker detection).

        Returns
        -------
        (corrected_angle_deg, correction_applied)
            corrected_angle_deg — rectified tuft angle
            correction_applied  — True if fiducial was detected and reference is set
        """
        result = self.detect(frame)
        if result is None or not result.reference_set:
            return raw_angle_deg, False
        return raw_angle_deg - result.correction_deg, True

    def draw(self, frame: np.ndarray, result: FiducialResult) -> np.ndarray:
        """
        Annotate *frame* with the detected marker outline, axes, and correction.
        Returns a copy; does not modify *frame* in-place.
        """
        out = frame.copy()
        c = result.corners.astype(int)

        # Marker outline
        cv2.polylines(out, [c.reshape((-1, 1, 2))], isClosed=True, color=(255, 200, 0), thickness=2)

        # Corner dots
        for pt in c:
            cv2.circle(out, tuple(pt), 4, (255, 200, 0), -1)

        # Top-edge direction arrow (TL → TR = reference edge)
        tl, tr = c[0], c[1]
        cv2.arrowedLine(out, tuple(tl), tuple(tr), (0, 200, 255), 2, tipLength=0.25)

        # Label
        centre = c.mean(axis=0).astype(int)
        status = f"ref={self._reference_angle:.1f}\xb0" if self._reference_angle is not None else "no ref"
        label = f"ID{result.marker_id}  {result.angle_deg:.1f}\xb0  corr={result.correction_deg:+.1f}\xb0  [{status}]"
        cv2.putText(
            out, label,
            (int(c[:, 0].min()), int(c[:, 1].min()) - 8),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 200, 0), 1,
        )
        return out

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _marker_angle(corners: np.ndarray) -> float:
        """
        Compute the rotation angle of the marker from its corner array.

        Uses the vector from top-left (corners[0]) → top-right (corners[1])
        as the reference edge. This edge should be aligned to the freestream
        (or chord) direction when the fiducial is mounted correctly.

        Returns angle in degrees, normalised to [−90°, +90°].
        """
        tl, tr = corners[0], corners[1]
        dx = float(tr[0] - tl[0])
        dy = float(tr[1] - tl[1])
        angle = float(np.degrees(np.arctan2(dy, dx)))
        # Normalise to −90…+90
        if angle > 90.0:
            angle -= 180.0
        elif angle < -90.0:
            angle += 180.0
        return angle


# ------------------------------------------------------------------
# Marker generation helper
# ------------------------------------------------------------------

def generate_marker_image(
    marker_id: int = 0,
    size_px: int = 400,
    border_px: int = 40,
    dict_type: Optional[int] = None,
    output_path: str = "docs/fiducial/aruco_id0_4x4.png",
) -> np.ndarray:
    """
    Generate and optionally save an ArUco marker image with a white border.

    Parameters
    ----------
    marker_id : int
        ArUco marker ID to encode.
    size_px : int
        Side length of the marker (pixels), excluding border.
    border_px : int
        White border width in pixels (required for reliable detection).
    output_path : str, optional
        If provided, write the image to this path.

    Returns
    -------
    np.ndarray
        Grayscale image of the marker with border.
    """
    if not _ARUCO_AVAILABLE:
        raise ImportError("opencv-contrib-python required for marker generation.")

    _dict_type = dict_type if dict_type is not None else _aruco_mod.DICT_4X4_50
    aruco_dict = _aruco_mod.getPredefinedDictionary(_dict_type)

    marker = np.zeros((size_px, size_px), dtype=np.uint8)
    _aruco_mod.generateImageMarker(aruco_dict, marker_id, size_px, marker)

    # Add white border
    total = size_px + 2 * border_px
    bordered = np.full((total, total), 255, dtype=np.uint8)
    bordered[border_px : border_px + size_px, border_px : border_px + size_px] = marker

    if output_path:
        import os
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, bordered)
        logger.info("Marker image saved: %s (%dx%d px)", output_path, total, total)

    return bordered


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate ArUco fiducial marker")
    parser.add_argument("--id", type=int, default=0, help="Marker ID (default 0)")
    parser.add_argument("--size", type=int, default=400, help="Marker size in pixels")
    parser.add_argument("--output", default="docs/fiducial/aruco_id0_4x4.png")
    args = parser.parse_args()

    img = generate_marker_image(marker_id=args.id, size_px=args.size, output_path=args.output)
    print(f"Marker generated: {img.shape[1]}x{img.shape[0]} px → {args.output}")
    print("Print at physical size ≥ 80 mm for reliable detection at 300–600 mm distance.")
