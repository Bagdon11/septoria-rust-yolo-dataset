#!/usr/bin/env python
"""Validate an Ultralytics YOLO dataset after it has been built."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

CLASS_COUNT = 4
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("data/processed"))
    return parser.parse_args()


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def main() -> None:
    root = parse_args().root
    image_totals: Counter[str] = Counter()
    box_totals: Counter[int] = Counter()
    all_stems: dict[str, str] = {}

    for split in ("train", "val", "test"):
        image_dir = root / "images" / split
        label_dir = root / "labels" / split
        if not image_dir.is_dir() or not label_dir.is_dir():
            fail(f"missing {split} image or label directory")
        images = sorted(
            path for path in image_dir.iterdir() if path.suffix.lower() in IMAGE_SUFFIXES
        )
        labels = sorted(label_dir.glob("*.txt"))
        label_stems = {path.stem for path in labels}
        image_stems = {path.stem for path in images}
        if image_stems != label_stems:
            missing_labels = image_stems - label_stems
            missing_images = label_stems - image_stems
            fail(
                f"{split}: image/label mismatch; missing labels={sorted(missing_labels)}, "
                f"missing images={sorted(missing_images)}"
            )
        for image in images:
            if image.stem in all_stems:
                fail(
                    f"{image.stem} occurs in both {all_stems[image.stem]} and {split}"
                )
            all_stems[image.stem] = split
            image_totals[split] += 1
        for label in labels:
            for line_number, line in enumerate(
                label.read_text(encoding="utf-8").splitlines(), start=1
            ):
                if not line.strip():
                    continue
                fields = line.split()
                if len(fields) < 5:
                    fail(f"{label}: invalid row at line {line_number}")
                try:
                    class_id = int(fields[0])
                    values = list(map(float, fields[1:5]))
                except ValueError:
                    fail(f"{label}: non-numeric row at line {line_number}")
                if not 0 <= class_id < CLASS_COUNT:
                    fail(f"{label}: unsupported class {class_id}")
                x, y, width, height = values
                if not all(0 <= value <= 1 for value in values):
                    fail(f"{label}: coordinate outside 0-1")
                if width <= 0 or height <= 0:
                    fail(f"{label}: non-positive box")
                if (
                    x - width / 2 < -1e-6
                    or x + width / 2 > 1 + 1e-6
                    or y - height / 2 < -1e-6
                    or y + height / 2 > 1 + 1e-6
                ):
                    fail(f"{label}: box crosses image edge")
                box_totals[class_id] += 1

    if not all(image_totals[split] for split in ("train", "val", "test")):
        fail("train, validation, and test must each contain images")
    print(
        f"OK: images={dict(image_totals)}, "
        f"boxes={{0: {box_totals[0]}, 1: {box_totals[1]}, "
        f"2: {box_totals[2]}, 3: {box_totals[3]}}}"
    )


if __name__ == "__main__":
    main()

