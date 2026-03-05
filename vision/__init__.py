"""
vision — Tuft-based angle of attack detection pipeline.

Modules:
    tuft_detector   Core detection: HSV segmentation + PCA line fitting
    calibration     AoA calibration: polynomial mapping from image angle to AoA
    fiducial        ArUco marker detection and angle rectification (dev rig)
    pipeline        End-to-end capture → detect → [rectify] → calibrate → output
"""
