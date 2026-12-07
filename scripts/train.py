#!/usr/bin/env python
"""Train the configured Ultralytics YOLO detector."""

from __future__ import annotations

from ultralytics import YOLO


def main() -> None:
    model = YOLO("yolo11n.pt")
    model.train(
        data="data/processed/dataset.yaml",
        epochs=100,
        imgsz=640,
        batch=16,
        patience=30,
        device=0,
        workers=8,
        project="runs",
        name="septoria-rust",
        pretrained=True,
        plots=True,
        cache=False,
    )


if __name__ == "__main__":
    main()

