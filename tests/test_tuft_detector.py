"""
Tests for vision.tuft_detector and vision.calibration.

Run with:
    python -m pytest tests/ -v
"""

import numpy as np
import pytest

from vision.calibration import AoACalibrator, CalibrationError
from vision.tuft_detector import TuftDetection, TuftDetector


# ---------------------------------------------------------------------------
# Helpers: synthetic frame builders
# ---------------------------------------------------------------------------

def _blank(h: int = 480, w: int = 640) -> np.ndarray:
    """Return a black BGR frame."""
    return np.zeros((h, w, 3), dtype=np.uint8)


def _draw_red_line(
    frame: np.ndarray,
    cx: int,
    cy: int,
    length: int,
    angle_deg: float,
) -> None:
    """Draw a bright-red thick line (simulates a tuft) centred at (cx, cy)."""
    rad = np.radians(angle_deg)
    dx = int(length / 2 * np.cos(rad))
    dy = int(length / 2 * np.sin(rad))
    pt1 = (cx - dx, cy - dy)
    pt2 = (cx + dx, cy + dy)
    # OpenCV BGR: (0, 0, 255) = pure red
    frame[...] = 0  # clear
    import cv2
    cv2.line(frame, pt1, pt2, (0, 0, 255), thickness=8)


# ---------------------------------------------------------------------------
# TuftDetector tests
# ---------------------------------------------------------------------------

class TestTuftDetector:
    def setup_method(self):
        self.detector = TuftDetector()

    def test_no_tufts_on_blank_frame(self):
        frame = _blank()
        detections = self.detector.detect(frame)
        assert detections == []

    def test_detects_horizontal_red_tuft(self):
        frame = _blank()
        _draw_red_line(frame, cx=320, cy=240, length=120, angle_deg=0.0)
        detections = self.detector.detect(frame)
        assert len(detections) >= 1
        best = detections[0]
        assert abs(best.angle_deg) < 15.0, f"Expected ~0°, got {best.angle_deg:.1f}°"

    def test_detects_angled_red_tuft(self):
        frame = _blank()
        target_angle = 30.0
        _draw_red_line(frame, cx=320, cy=240, length=120, angle_deg=target_angle)
        detections = self.detector.detect(frame)
        assert len(detections) >= 1
        best = detections[0]
        # PCA angle is ambiguous by 180°; check either polarity
        measured = best.angle_deg
        error = min(abs(measured - target_angle), abs(measured - target_angle + 180))
        assert error < 20.0, f"Angle error too large: expected ~{target_angle}°, got {measured:.1f}°"

    def test_returns_tufts_sorted_by_confidence(self):
        frame = _blank(480, 640)
        import cv2
        # Draw two red lines of different lengths (longer = higher aspect = higher confidence)
        cv2.line(frame, (50, 240), (250, 240), (0, 0, 255), 8)   # 200px wide
        cv2.line(frame, (400, 240), (440, 240), (0, 0, 255), 8)  # 40px wide
        detections = self.detector.detect(frame)
        if len(detections) >= 2:
            assert detections[0].confidence >= detections[1].confidence

    def test_area_filter_rejects_tiny_blobs(self):
        frame = _blank()
        import cv2
        # Draw a 3×3 red dot — below min_area
        cv2.circle(frame, (320, 240), 2, (0, 0, 255), -1)
        detections = self.detector.detect(frame)
        assert detections == []

    def test_aspect_ratio_filter_rejects_squares(self):
        frame = _blank()
        import cv2
        # Draw a large red square — area OK but aspect ratio ≈ 1
        cv2.rectangle(frame, (200, 180), (440, 300), (0, 0, 255), -1)
        detections = self.detector.detect(frame)
        assert detections == []

    def test_draw_detections_returns_same_shape(self):
        frame = _blank()
        _draw_red_line(frame, cx=320, cy=240, length=120, angle_deg=10.0)
        detections = self.detector.detect(frame)
        annotated = self.detector.draw_detections(frame, detections)
        assert annotated.shape == frame.shape

    def test_draw_detections_empty_list_does_not_crash(self):
        frame = _blank()
        result = self.detector.draw_detections(frame, [])
        assert result.shape == frame.shape

    def test_roi_restricts_detection_area(self):
        frame = _blank(480, 640)
        # Draw tuft in left half only
        _draw_red_line(frame, cx=100, cy=240, length=120, angle_deg=0.0)
        # ROI set to right half — should find nothing
        detector_roi = TuftDetector(config={"roi": [320, 0, 320, 480]})
        detections = detector_roi.detect(frame)
        assert detections == []

    def test_detection_dataclass_fields(self):
        frame = _blank()
        _draw_red_line(frame, cx=320, cy=240, length=120, angle_deg=0.0)
        detections = self.detector.detect(frame)
        if detections:
            d = detections[0]
            assert isinstance(d.angle_deg, float)
            assert 0.0 <= d.confidence <= 1.0
            assert len(d.centroid) == 2
            assert len(d.tip) == 2
            assert d.area > 0


# ---------------------------------------------------------------------------
# AoACalibrator tests
# ---------------------------------------------------------------------------

class TestAoACalibrator:
    def test_linear_fit_exact(self):
        cal = AoACalibrator(degree=1)
        # AoA = 2 * image_angle − 5
        pairs = [(-10.0, -25.0), (0.0, -5.0), (10.0, 15.0), (20.0, 35.0)]
        for img, aoa in pairs:
            cal.add_point(img, aoa)
        cal.fit()
        assert cal.is_fitted
        result = cal.tuft_to_aoa(5.0)
        assert abs(result - 5.0) < 0.01

    def test_raises_without_enough_points(self):
        cal = AoACalibrator(degree=2)
        cal.add_point(0.0, 0.0)   # need 3 for degree-2
        cal.add_point(5.0, 5.0)
        with pytest.raises(CalibrationError):
            cal.fit()

    def test_raises_on_unfitted_use(self):
        cal = AoACalibrator()
        with pytest.raises(CalibrationError):
            cal.tuft_to_aoa(10.0)

    def test_save_and_load_roundtrip(self, tmp_path):
        cal = AoACalibrator(degree=1)
        cal.add_point(-5.0, -4.0)
        cal.add_point(0.0, 1.0)
        cal.add_point(10.0, 12.0)
        cal.fit()

        path = tmp_path / "cal.json"
        cal.save(path)

        loaded = AoACalibrator.load(path)
        assert loaded.is_fitted
        assert loaded.degree == 1
        assert abs(loaded.tuft_to_aoa(0.0) - cal.tuft_to_aoa(0.0)) < 1e-6

    def test_load_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            AoACalibrator.load(tmp_path / "nonexistent.json")

    def test_residuals_near_zero_for_perfect_data(self):
        cal = AoACalibrator(degree=1)
        for x in range(-5, 6):
            cal.add_point(float(x), float(x) * 1.5 + 2.0)
        cal.fit()
        resid = cal.residuals()
        assert np.max(np.abs(resid)) < 1e-8

    def test_batch_conversion_matches_scalar(self):
        cal = AoACalibrator(degree=1)
        cal.add_point(-10.0, -8.0)
        cal.add_point(10.0, 12.0)
        cal.fit()
        angles = np.array([-5.0, 0.0, 5.0])
        batch = cal.tuft_to_aoa_batch(angles)
        for a, b in zip(angles, batch):
            assert abs(b - cal.tuft_to_aoa(a)) < 1e-10

    def test_n_points_tracks_additions(self):
        cal = AoACalibrator()
        assert cal.n_points == 0
        cal.add_point(0.0, 0.0)
        assert cal.n_points == 1
        cal.add_point(5.0, 5.0)
        assert cal.n_points == 2

    def test_clear_points_resets_fit(self):
        cal = AoACalibrator()
        cal.add_point(0.0, 0.0)
        cal.add_point(5.0, 5.0)
        cal.fit()
        assert cal.is_fitted
        cal.clear_points()
        assert cal.n_points == 0
        assert not cal.is_fitted


# ---------------------------------------------------------------------------
# Pipeline integration smoke test
# ---------------------------------------------------------------------------

class TestPipelineSmokeTest:
    """Runs a few frames through the full pipeline without a camera."""

    def test_process_frame_no_tuft(self):
        from vision.pipeline import AoAPipeline
        pipeline = AoAPipeline(source=0)
        frame = _blank()
        out = pipeline.process_frame(frame, frame_index=0)
        assert out.n_tufts == 0
        assert out.aoa_deg is None
        assert out.raw_angle_deg is None
        assert out.confidence == 0.0

    def test_process_frame_with_calibrator(self):
        from vision.pipeline import AoAPipeline
        cal = AoACalibrator(degree=1)
        cal.add_point(-10.0, -8.0)
        cal.add_point(10.0, 12.0)
        cal.fit()

        pipeline = AoAPipeline(source=0, calibrator=cal)
        frame = _blank()
        _draw_red_line(frame, cx=320, cy=240, length=120, angle_deg=0.0)
        out = pipeline.process_frame(frame, frame_index=0)
        # If a tuft is detected, aoa_deg should be a float
        if out.n_tufts > 0:
            assert out.aoa_deg is not None
            assert isinstance(out.aoa_deg, float)

    def test_can_frame_length(self):
        from vision.pipeline import PipelineOutput, build_can_frame
        out = PipelineOutput(
            timestamp=0.0, frame_index=0,
            raw_angle_deg=-12.5, aoa_deg=8.3,
            n_tufts=2, confidence=0.85,
        )
        frame = build_can_frame(out)
        assert len(frame) == 8

    def test_can_frame_checksum(self):
        from vision.pipeline import PipelineOutput, build_can_frame
        out = PipelineOutput(
            timestamp=0.0, frame_index=0,
            raw_angle_deg=0.0, aoa_deg=0.0,
            n_tufts=1, confidence=1.0,
        )
        frame_bytes = build_can_frame(out)
        checksum = 0
        for b in frame_bytes[:7]:
            checksum ^= b
        assert checksum == frame_bytes[7]
