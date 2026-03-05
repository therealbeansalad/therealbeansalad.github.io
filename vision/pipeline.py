"""
pipeline.py — End-to-end AoA sensing pipeline.

Capture → Detect → [Rectify] → Calibrate → Output (CAN / Serial / display)

Run from the repo root:
    python -m vision.pipeline --camera 0 --calibration cal/calibration.json --display
    python -m vision.pipeline --source recording.mp4 --calibration cal/calibration.json

Dev rig with fiducial rectification:
    python -m vision.pipeline --camera 0 --fiducial --fiducial-id 0 --display
    (press 'r' in the display window to lock the reference angle)
"""

from __future__ import annotations

import argparse
import logging
import struct
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

import cv2
import numpy as np

from .calibration import AoACalibrator, CalibrationError
from .fiducial import FiducialRectifier, FiducialResult
from .tuft_detector import TuftDetection, TuftDetector

logger = logging.getLogger(__name__)

# picamera2 is the correct capture backend for the Pi Camera Module 3 (IMX708)
# under Raspberry Pi OS Bookworm (libcamera stack). Falls back gracefully to
# cv2.VideoCapture for USB webcams and video files.
try:
    from picamera2 import Picamera2 as _Picamera2
    _PICAMERA2_AVAILABLE = True
    logger.debug("picamera2 available — Pi Camera Module 3 supported.")
except ImportError:
    _Picamera2 = None  # type: ignore[assignment,misc]
    _PICAMERA2_AVAILABLE = False
    logger.debug("picamera2 not found — falling back to cv2.VideoCapture (USB webcams / files only).")


@dataclass
class PipelineOutput:
    """Result of processing one video frame."""
    timestamp: float                   # Unix time of frame capture
    frame_index: int                   # Frame counter (0-based)
    raw_angle_deg: Optional[float]     # Confidence-weighted mean tuft image angle
    rectified_angle_deg: Optional[float]  # Fiducial-corrected angle (same as raw if no fiducial)
    aoa_deg: Optional[float]           # Calibrated AoA (None if uncalibrated)
    n_tufts: int                       # Number of valid tufts detected
    confidence: float                  # Mean detection confidence [0.0, 1.0]
    fiducial: Optional[FiducialResult] = field(default=None)
    detections: list[TuftDetection] = field(default_factory=list, repr=False)
    annotated_frame: Optional[np.ndarray] = field(default=None, repr=False)


class AoAPipeline:
    """
    End-to-end angle of attack sensing pipeline.

    Parameters
    ----------
    source : int | str
        Camera index (int) or path to a video file (str).
    calibrator : AoACalibrator, optional
        Pre-fitted or pre-loaded calibrator. If None, raw_angle is output but
        aoa_deg will always be None.
    detector_config : dict, optional
        Overrides for TuftDetector configuration.
    rectifier : FiducialRectifier, optional
        Fiducial-based angle rectifier. When supplied, the pipeline corrects
        tuft angles against the ArUco marker reference before calibration.
        Primarily used in the dev/test rig — not required for production.
    on_output : callable, optional
        Callback(PipelineOutput) invoked after each frame. Useful for custom
        output handlers (logging, CAN transmit, etc.).
    """

    def __init__(
        self,
        source: int | str = 0,
        calibrator: Optional[AoACalibrator] = None,
        detector_config: Optional[dict] = None,
        rectifier: Optional[FiducialRectifier] = None,
        on_output: Optional[Callable[[PipelineOutput], None]] = None,
        force_v4l2: bool = False,
    ) -> None:
        self.source = source
        self.calibrator = calibrator
        self.detector = TuftDetector(config=detector_config)
        self.rectifier = rectifier
        self.on_output = on_output
        self.force_v4l2 = force_v4l2
        self._cap: Optional[cv2.VideoCapture] = None
        self._picam2: Optional[object] = None   # Picamera2 instance when active
        self._use_picam2: bool = False
        self._running = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_frame(self, frame: np.ndarray, frame_index: int = 0) -> PipelineOutput:
        """Process a single BGR frame and return a PipelineOutput."""
        detections = self.detector.detect(frame)

        raw_angle: Optional[float] = None
        rectified_angle: Optional[float] = None
        aoa: Optional[float] = None
        confidence = 0.0
        fiducial_result: Optional[FiducialResult] = None

        if detections:
            total_conf = sum(d.confidence for d in detections)
            raw_angle = sum(d.angle_deg * d.confidence for d in detections) / total_conf
            confidence = total_conf / len(detections)

            # Fiducial rectification (dev rig)
            if self.rectifier is not None:
                fiducial_result = self.rectifier.detect(frame)
                if fiducial_result is not None and fiducial_result.reference_set:
                    rectified_angle = raw_angle - fiducial_result.correction_deg
                else:
                    rectified_angle = raw_angle
            else:
                rectified_angle = raw_angle

            # Calibration: use rectified angle if available
            angle_for_cal = rectified_angle if rectified_angle is not None else raw_angle
            if self.calibrator and self.calibrator.is_fitted and angle_for_cal is not None:
                try:
                    aoa = self.calibrator.tuft_to_aoa(angle_for_cal)
                except CalibrationError:
                    pass

        annotated = self.detector.draw_detections(frame, detections)
        if fiducial_result is not None:
            annotated = self.rectifier.draw(annotated, fiducial_result)
        self._overlay_aoa(annotated, aoa, rectified_angle, confidence, len(detections),
                          fiducial_ok=fiducial_result is not None)

        return PipelineOutput(
            timestamp=time.time(),
            frame_index=frame_index,
            raw_angle_deg=raw_angle,
            rectified_angle_deg=rectified_angle,
            aoa_deg=aoa,
            n_tufts=len(detections),
            confidence=confidence,
            fiducial=fiducial_result,
            detections=detections,
            annotated_frame=annotated,
        )

    def run(self, display: bool = False, max_frames: Optional[int] = None) -> None:
        """
        Open the video source and run the pipeline until stopped or EOF.

        Parameters
        ----------
        display : bool
            Show annotated frames in an OpenCV window ('q' to quit).
        max_frames : int, optional
            Stop after this many frames (useful for testing).
        """
        self._open_source()
        self._running = True
        frame_index = 0
        fps_timer = time.monotonic()
        fps_count = 0

        try:
            while self._running:
                ret, frame = self._read_frame()
                if not ret or frame is None:
                    if isinstance(self.source, str):
                        logger.info("End of video file.")
                    else:
                        logger.warning("Frame capture failed.")
                    break

                output = self.process_frame(frame, frame_index)
                frame_index += 1
                fps_count += 1

                # Log throughput every 5 s
                elapsed = time.monotonic() - fps_timer
                if elapsed >= 5.0:
                    logger.info("Pipeline: %.1f fps | AoA: %s",
                                fps_count / elapsed,
                                f"{output.aoa_deg:.1f}°" if output.aoa_deg is not None else "—")
                    fps_timer = time.monotonic()
                    fps_count = 0

                if self.on_output:
                    self.on_output(output)

                if display and output.annotated_frame is not None:
                    cv2.imshow("AoA Sensor", output.annotated_frame)
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord("q"):
                        break
                    elif key == ord("r") and self.rectifier is not None:
                        if self.rectifier.set_reference(frame):
                            logger.info("Fiducial reference locked at %.2f°",
                                        self.rectifier.reference_angle)
                        else:
                            logger.warning("Could not lock reference — marker not found.")

                if max_frames is not None and frame_index >= max_frames:
                    break
        finally:
            self.stop()

    def stop(self) -> None:
        """Release the camera and destroy display windows."""
        self._running = False
        if self._use_picam2 and self._picam2 is not None:
            try:
                self._picam2.stop()  # type: ignore[union-attr]
            except Exception:
                pass
            self._picam2 = None
            self._use_picam2 = False
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        cv2.destroyAllWindows()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _open_source(self) -> None:
        """
        Open the video source using the best available backend.

        Priority for integer (camera index) sources:
          1. picamera2 — if available and not force_v4l2. Required for
             Pi Camera Module 3 (IMX708) which uses the libcamera stack
             and does NOT expose a standard V4L2 device node.
          2. cv2.VideoCapture — for USB webcams or when picamera2 is absent.

        String sources (file paths) always use cv2.VideoCapture.
        """
        use_picam2 = (
            isinstance(self.source, int)
            and _PICAMERA2_AVAILABLE
            and not self.force_v4l2
        )

        if use_picam2:
            self._picam2 = _Picamera2(self.source)  # type: ignore[call-arg]
            cfg = self._picam2.create_video_configuration(  # type: ignore[union-attr]
                main={"size": (1280, 720), "format": "BGR888"}
            )
            self._picam2.configure(cfg)  # type: ignore[union-attr]
            self._picam2.start()         # type: ignore[union-attr]
            self._use_picam2 = True
            logger.info("Opened Pi Camera %d via picamera2: 1280×720 BGR888", self.source)
        else:
            self._use_picam2 = False
            self._cap = cv2.VideoCapture(self.source)
            if not self._cap.isOpened():
                raise RuntimeError(f"Cannot open video source: {self.source!r}")
            if isinstance(self.source, int):
                self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                self._cap.set(cv2.CAP_PROP_FPS, 30)
            w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = self._cap.get(cv2.CAP_PROP_FPS)
            logger.info("Opened source %r via VideoCapture: %dx%d @ %.1f fps",
                        self.source, w, h, fps)

    def _read_frame(self) -> tuple[bool, Optional[np.ndarray]]:
        """Read one frame from whichever backend is active."""
        if self._use_picam2 and self._picam2 is not None:
            frame = self._picam2.capture_array("main")  # type: ignore[union-attr]
            return True, frame
        if self._cap is not None:
            ret, frame = self._cap.read()
            return ret, frame if ret else None
        return False, None

    @staticmethod
    def _overlay_aoa(
        frame: np.ndarray,
        aoa: Optional[float],
        rectified_angle: Optional[float],
        confidence: float,
        n_tufts: int,
        fiducial_ok: bool = False,
    ) -> None:
        """Draw AoA readout and status bar onto *frame* in-place."""
        h, w = frame.shape[:2]

        # Status bar background
        cv2.rectangle(frame, (0, 0), (w, 52), (30, 30, 30), -1)

        # AoA value (large)
        if aoa is not None:
            aoa_text = f"AoA: {aoa:+.1f}\xb0"
            colour = (0, 255, 150) if abs(aoa) < 12 else (0, 80, 255)
        else:
            aoa_text = "AoA: --.-\xb0"
            colour = (120, 120, 120)
        cv2.putText(frame, aoa_text, (12, 38), cv2.FONT_HERSHEY_SIMPLEX, 1.1, colour, 2)

        # Rectified angle, confidence, fiducial status
        angle_text = (
            f"rect={rectified_angle:+.1f}\xb0" if rectified_angle is not None else "rect=--.-\xb0"
        )
        fid_text = "FID:OK" if fiducial_ok else "FID:--"
        info_text = f"  tufts={n_tufts}  conf={confidence:.2f}  {angle_text}  {fid_text}"
        cv2.putText(frame, info_text, (12, h - 10), cv2.FONT_HERSHEY_SIMPLEX,
                    0.45, (180, 180, 180), 1)


# ------------------------------------------------------------------
# CAN frame builder (used by firmware integration)
# ------------------------------------------------------------------

def build_can_frame(output: PipelineOutput, can_id: int = 0x620) -> bytes:
    """
    Encode a PipelineOutput into an 8-byte CAN data frame.

    Format (see hardware/system_block_diagram.md for field spec):
      Bytes 0–1: AoA × 10 (int16, tenths of a degree)
      Byte  2:   Confidence × 100 (uint8, 0–100)
      Byte  3:   Number of tufts (uint8)
      Bytes 4–5: Raw image angle × 10 (int16)
      Byte  6:   Status flags (uint8)
      Byte  7:   XOR checksum of bytes 0–6
    """
    aoa_raw = int((output.aoa_deg or 0.0) * 10)
    img_raw = int((output.raw_angle_deg or 0.0) * 10)
    conf = int(output.confidence * 100)
    n = output.n_tufts

    flags = 0
    flags |= (1 << 0)  # camera OK (assumed if we got here)
    if output.aoa_deg is not None:
        flags |= (1 << 1)   # calibration loaded
    if output.confidence < 0.5:
        flags |= (1 << 2)   # low confidence
    if output.n_tufts == 0:
        flags |= (1 << 3)   # no tufts

    data = struct.pack(">hBBhB",
                       max(-32768, min(32767, aoa_raw)),
                       max(0, min(255, conf)),
                       max(0, min(255, n)),
                       max(-32768, min(32767, img_raw)),
                       flags)
    checksum = 0
    for b in data:
        checksum ^= b
    return data + bytes([checksum])


# ------------------------------------------------------------------
# CLI entry point
# ------------------------------------------------------------------

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="AoA Sensor Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Production (no fiducial):
    python -m vision.pipeline --camera 0 --calibration cal/cal.json --display

  Dev rig with fiducial rectification:
    python -m vision.pipeline --camera 0 --fiducial --display
    (press 'r' in the window to lock the reference angle from the ArUco marker)

  Video file:
    python -m vision.pipeline --source recording.mp4 --fiducial --fiducial-id 0
""",
    )
    p.add_argument("--camera", type=int, default=0, help="Camera index (default 0)")
    p.add_argument("--source", type=str, default=None,
                   help="Video file path (overrides --camera)")
    p.add_argument("--calibration", type=str, default=None,
                   help="Path to calibration JSON file")
    p.add_argument("--display", action="store_true", help="Show live annotated video")
    p.add_argument("--max-frames", type=int, default=None,
                   help="Stop after N frames")
    # Fiducial / dev rig options
    p.add_argument("--fiducial", action="store_true",
                   help="Enable ArUco fiducial rectification (dev rig mode)")
    p.add_argument("--fiducial-id", type=int, default=0,
                   help="ArUco marker ID to track (default 0)")
    p.add_argument("--set-reference", action="store_true",
                   help="Detect marker in first frame and lock as reference, then run")
    p.add_argument("--no-picamera2", action="store_true",
                   help="Force cv2.VideoCapture even if picamera2 is available (use for USB webcams)")
    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    calibrator = None
    if args.calibration:
        calibrator = AoACalibrator.load(args.calibration)

    rectifier = None
    if args.fiducial:
        rectifier = FiducialRectifier(marker_id=args.fiducial_id)
        logger.info("Fiducial rectification enabled (marker ID %d). "
                    "Press 'r' in display window to lock reference angle.",
                    args.fiducial_id)

    source = args.source if args.source else args.camera

    pipeline = AoAPipeline(
        source=source,
        calibrator=calibrator,
        rectifier=rectifier,
        force_v4l2=args.no_picamera2,
        on_output=lambda out: logger.debug(
            "frame=%d  aoa=%s  rect=%s  conf=%.2f  tufts=%d  fid=%s",
            out.frame_index,
            f"{out.aoa_deg:.1f}" if out.aoa_deg is not None else "—",
            f"{out.rectified_angle_deg:.1f}" if out.rectified_angle_deg is not None else "—",
            out.confidence,
            out.n_tufts,
            "OK" if out.fiducial else "--",
        ),
    )

    # Auto-set reference from first frame if requested
    if args.set_reference and rectifier is not None:
        pipeline._open_source()
        ret, first_frame = pipeline._read_frame()
        if ret and first_frame is not None and rectifier.set_reference(first_frame):
            logger.info("Reference angle set from first frame: %.2f°", rectifier.reference_angle)
        else:
            logger.warning("Could not set reference from first frame.")
        pipeline.stop()

    pipeline.run(display=args.display, max_frames=args.max_frames)
