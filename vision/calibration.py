"""
calibration.py — AoA calibration: maps raw tuft image angle to physical AoA.

Workflow
--------
1. At known AoA conditions (wind tunnel or static ground test), record pairs of
   (tuft_image_angle, true_aoa_deg).
2. Call AoACalibrator.add_point() for each pair, then .fit() to compute the
   polynomial mapping.
3. Save with .save(); reload with AoACalibrator.load() at runtime.
4. Use .tuft_to_aoa() to convert detector output to physical AoA.

The relationship between image angle and AoA is typically close to linear
(slope ≈ 1 for a camera mounted perpendicular to the aircraft axis), but a
low-degree polynomial handles small non-linearities from lens projection and
tuft attachment geometry.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)


class CalibrationError(RuntimeError):
    """Raised when calibration cannot be completed or applied."""


class AoACalibrator:
    """
    Polynomial calibration mapping tuft image angle → physical AoA.

    Parameters
    ----------
    degree : int
        Polynomial degree. 1 (linear) is usually sufficient; use 2 or 3 only if
        residuals from a linear fit are clearly systematic.

    Example
    -------
    >>> cal = AoACalibrator(degree=1)
    >>> for img_angle, aoa in recorded_pairs:
    ...     cal.add_point(img_angle, aoa)
    >>> cal.fit()
    >>> print(cal.tuft_to_aoa(-12.5))
    """

    def __init__(self, degree: int = 1) -> None:
        if degree < 1:
            raise ValueError("degree must be ≥ 1")
        self.degree = degree
        self._points: list[tuple[float, float]] = []   # (image_angle, true_aoa)
        self._coefficients: Optional[np.ndarray] = None

    # ------------------------------------------------------------------
    # Building calibration data
    # ------------------------------------------------------------------

    def add_point(self, image_angle_deg: float, true_aoa_deg: float) -> None:
        """Record one (image_angle, true_aoa) calibration pair."""
        self._points.append((float(image_angle_deg), float(true_aoa_deg)))
        self._coefficients = None  # invalidate previous fit

    def clear_points(self) -> None:
        """Remove all calibration points."""
        self._points.clear()
        self._coefficients = None

    @property
    def n_points(self) -> int:
        return len(self._points)

    # ------------------------------------------------------------------
    # Fitting
    # ------------------------------------------------------------------

    def fit(self) -> np.ndarray:
        """
        Fit the polynomial to the accumulated calibration points.

        Returns
        -------
        np.ndarray
            Polynomial coefficients in descending order (as from np.polyfit).

        Raises
        ------
        CalibrationError
            If there are not enough points for the requested polynomial degree.
        """
        required = self.degree + 1
        if self.n_points < required:
            raise CalibrationError(
                f"Need ≥{required} calibration points for degree-{self.degree} "
                f"polynomial; have {self.n_points}."
            )
        angles, aoas = zip(*self._points)
        self._coefficients = np.polyfit(angles, aoas, self.degree)
        residuals = np.array(aoas) - np.polyval(self._coefficients, np.array(angles))
        rms = float(np.sqrt(np.mean(residuals**2)))
        logger.info(
            "Calibration fit: degree=%d  n=%d  RMS residual=%.3f°",
            self.degree, self.n_points, rms,
        )
        return self._coefficients.copy()

    @property
    def is_fitted(self) -> bool:
        return self._coefficients is not None

    def residuals(self) -> np.ndarray:
        """Return per-point residuals (true_aoa − predicted_aoa) after fitting."""
        if not self.is_fitted:
            raise CalibrationError("Calibrator has not been fitted yet.")
        angles = np.array([p[0] for p in self._points])
        aoas = np.array([p[1] for p in self._points])
        return aoas - np.polyval(self._coefficients, angles)

    # ------------------------------------------------------------------
    # Applying calibration
    # ------------------------------------------------------------------

    def tuft_to_aoa(self, image_angle_deg: float) -> float:
        """
        Convert a tuft image angle to physical AoA (degrees).

        Raises
        ------
        CalibrationError
            If the calibrator has not been fitted.
        """
        if not self.is_fitted:
            raise CalibrationError(
                "Calibrator must be fitted (or loaded) before use."
            )
        return float(np.polyval(self._coefficients, image_angle_deg))

    def tuft_to_aoa_batch(self, image_angles: np.ndarray) -> np.ndarray:
        """Vectorised version of tuft_to_aoa for an array of angles."""
        if not self.is_fitted:
            raise CalibrationError("Calibrator must be fitted before use.")
        return np.polyval(self._coefficients, np.asarray(image_angles, dtype=float))

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self, path: str | Path) -> None:
        """Serialise calibration to a JSON file."""
        data = {
            "degree": self.degree,
            "coefficients": self._coefficients.tolist() if self.is_fitted else None,
            "points": self._points,
        }
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(data, indent=2))
        logger.info("Calibration saved to %s", path)

    @classmethod
    def load(cls, path: str | Path) -> AoACalibrator:
        """
        Load a calibration from a JSON file previously created by .save().

        Raises
        ------
        FileNotFoundError
            If the file does not exist.
        CalibrationError
            If the file is malformed.
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Calibration file not found: {path}")
        try:
            data = json.loads(path.read_text())
            cal = cls(degree=data["degree"])
            cal._points = [tuple(p) for p in data.get("points", [])]
            if data.get("coefficients") is not None:
                cal._coefficients = np.array(data["coefficients"])
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            raise CalibrationError(f"Failed to parse calibration file: {exc}") from exc
        logger.info(
            "Calibration loaded from %s (degree=%d, n_points=%d, fitted=%s)",
            path, cal.degree, cal.n_points, cal.is_fitted,
        )
        return cal

    # ------------------------------------------------------------------
    # Interactive calibration helper (CLI)
    # ------------------------------------------------------------------

    @classmethod
    def interactive(cls, degree: int = 1) -> AoACalibrator:
        """
        CLI wizard: prompts the user to enter (image_angle, true_aoa) pairs,
        fits the polynomial, and returns the fitted calibrator.

        Usage: called from `python -m vision.calibration --interactive`
        """
        cal = cls(degree=degree)
        print(f"\n=== AoA Calibration Wizard (degree={degree}) ===")
        print("Enter calibration pairs. Type 'done' when finished.\n")
        while True:
            raw = input("  Image angle (deg) [or 'done']: ").strip()
            if raw.lower() == "done":
                break
            try:
                img_angle = float(raw)
                true_aoa = float(input("  True AoA (deg): ").strip())
                cal.add_point(img_angle, true_aoa)
                print(f"  → Recorded ({img_angle:.2f}°, {true_aoa:.2f}°) — {cal.n_points} points total\n")
            except ValueError:
                print("  Invalid input; enter a number or 'done'.\n")

        if cal.n_points < degree + 1:
            print(f"Not enough points ({cal.n_points}) for degree-{degree} fit. Exiting.")
            return cal

        cal.fit()
        resid = cal.residuals()
        print(f"\nFit complete. RMS residual: {np.sqrt(np.mean(resid**2)):.3f}°")
        print(f"Max residual:               {np.max(np.abs(resid)):.3f}°")
        return cal


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="AoA calibration tool")
    parser.add_argument("--interactive", action="store_true", help="Run interactive wizard")
    parser.add_argument("--degree", type=int, default=1, help="Polynomial degree")
    parser.add_argument("--output", default="cal/calibration.json", help="Output file path")
    args = parser.parse_args()

    if args.interactive:
        calibrator = AoACalibrator.interactive(degree=args.degree)
        if calibrator.is_fitted:
            calibrator.save(args.output)
            print(f"Saved to {args.output}")
