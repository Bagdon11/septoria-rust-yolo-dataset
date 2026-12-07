#!/usr/bin/env python
"""Validate incoming YOLO labels and create leakage-safe dataset splits."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

CLASS_NAMES = ("septoria", "stripe_rust", "leaf_rust", "black_rust")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
SPLITS = ("train", "val", "test")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("data/incoming/images.csv"))
    parser.add_argument("--images", type=Path, default=Path("data/incoming/images"))
    parser.add_argument("--labels", type=Path, default=Path("data/incoming/labels"))
    parser.add_argument("--output", type=Path, default=Path("data/processed"))
    parser.add_argument("--seed", default="septoria-rust-v1")
    parser.add_argument("--train-ratio", type=float, default=0.70)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    return parser.parse_args()


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def group_bucket(group_id: str, seed: str) -> float:
    digest = hashlib.sha256(f"{seed}:{group_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def select_split(group_id: str, seed: str, train_ratio: float, val_ratio: float) -> str:
    bucket = group_bucket(group_id, seed)
    if bucket < train_ratio:
        return "train"
    if bucket < train_ratio + val_ratio:
        return "val"
    return "test"


def read_manifest(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        fail(f"manifest not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"image_id", "relative_path", "group_id", "annotation_status"}
        missing = required - set(reader.fieldnames or ())
        if missing:
            fail(f"manifest is missing columns: {', '.join(sorted(missing))}")
        rows = list(reader)
    if not rows:
        fail("manifest contains no images")
    return rows


def validate_label(path: Path, image_id: str) -> list[int]:
    classes: list[int] = []
    if not path.exists():
        return classes
    for line_number, raw_line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not raw_line.strip():
            continue
        fields = raw_line.split()
        if len(fields) < 5:
            fail(f"{image_id}: invalid YOLO row at line {line_number}")
        try:
            class_id = int(fields[0])
            x, y, width, height = map(float, fields[1:5])
        except ValueError:
            fail(f"{image_id}: non-numeric YOLO row at line {line_number}")
        if not 0 <= class_id < len(CLASS_NAMES):
            fail(f"{image_id}: class_id {class_id} is not 0, 1, 2, or 3")
        if not all(0.0 <= value <= 1.0 for value in (x, y, width, height)):
            fail(f"{image_id}: coordinates outside 0-1 at line {line_number}")
        if width <= 0 or height <= 0:
            fail(f"{image_id}: non-positive box at line {line_number}")
        if x - width / 2 < -1e-6 or x + width / 2 > 1 + 1e-6:
            fail(f"{image_id}: box crosses an image edge at line {line_number}")
        if y - height / 2 < -1e-6 or y + height / 2 > 1 + 1e-6:
            fail(f"{image_id}: box crosses an image edge at line {line_number}")
        classes.append(class_id)
    return classes


def main() -> None:
    args = parse_args()
    if args.train_ratio <= 0 or args.val_ratio <= 0:
        fail("train and validation ratios must be positive")
    if args.train_ratio + args.val_ratio >= 1:
        fail("train and validation ratios must total less than 1")

    rows = read_manifest(args.manifest)
    seen_ids: set[str] = set()
    seen_groups: dict[str, str] = {}
    selected: list[tuple[dict[str, str], Path, Path, list[int], str]] = []

    for row in rows:
        image_id = row["image_id"].strip()
        relative_path = row["relative_path"].strip()
        group_id = row["group_id"].strip()
        status = row["annotation_status"].strip().lower()

        if not image_id or image_id in seen_ids:
            fail(f"image_id is blank or duplicated: {image_id!r}")
        seen_ids.add(image_id)
        if not group_id:
            fail(f"{image_id}: group_id is required to prevent data leakage")
        if status != "confirmed":
            continue
        image_path = args.images / Path(relative_path)
        if not image_path.is_file():
            fail(f"{image_id}: image not found: {image_path}")
        if image_path.suffix.lower() not in IMAGE_SUFFIXES:
            fail(f"{image_id}: unsupported image extension: {image_path.suffix}")

        label_path = args.labels / f"{Path(relative_path).with_suffix('').as_posix()}.txt"
        classes = validate_label(label_path, image_id)
        target_present = row.get("target_present", "").strip().lower()
        if target_present == "no" and classes:
            fail(f"{image_id}: target_present=no but a YOLO box exists")
        if target_present == "yes" and not classes:
            fail(f"{image_id}: target_present=yes but no YOLO box exists")

        split = select_split(
            group_id, args.seed, args.train_ratio, args.val_ratio
        )
        prior_split = seen_groups.setdefault(group_id, split)
        if prior_split != split:
            fail(f"group_id {group_id!r} crosses dataset splits")
        selected.append((row, image_path, label_path, classes, split))

    if not selected:
        fail("no confirmed images were found")

    output = args.output
    existing_generated = (
        [
            path
            for path in output.iterdir()
            if path.name != ".gitkeep"
        ]
        if output.exists()
        else []
    )
    if existing_generated:
        fail(f"output already exists; remove or choose another folder: {output}")
    output.mkdir(parents=True, exist_ok=True)
    placeholder = output / ".gitkeep"
    if placeholder.exists():
        placeholder.unlink()
    (output / "images").mkdir()
    (output / "labels").mkdir()

    summary: dict[str, object] = {
        "seed": args.seed,
        "images": Counter(),
        "boxes": {name: 0 for name in CLASS_NAMES},
        "groups": Counter(),
    }
    split_rows: list[dict[str, str]] = []

    for row, image_path, label_path, classes, split in selected:
        image_dir = output / "images" / split
        label_dir = output / "labels" / split
        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)
        image_id = row["image_id"].strip()
        destination_name = f"{image_id}{image_path.suffix.lower()}"
        shutil.copy2(image_path, image_dir / destination_name)
        destination_label = label_dir / f"{image_id}.txt"
        if label_path.exists():
            shutil.copy2(label_path, destination_label)
        else:
            destination_label.write_text("", encoding="utf-8")

        summary["images"][split] += 1
        summary["groups"][(split, row["group_id"].strip())] = 1
        for class_id in classes:
            summary["boxes"][CLASS_NAMES[class_id]] += 1
        split_rows.append(
            {
                "image_id": image_id,
                "group_id": row["group_id"].strip(),
                "split": split,
            }
        )

    group_summary = Counter(split_name for (split_name, _group_id) in summary["groups"])
    summary["groups"] = dict(group_summary)
    summary["images"] = dict(summary["images"])

    with (output / "splits.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("image_id", "group_id", "split"))
        writer.writeheader()
        writer.writerows(split_rows)

    dataset_yaml = "\n".join(
        [
            f"path: {output.resolve().as_posix()}",
            "train: images/train",
            "val: images/val",
            "test: images/test",
            "names:",
            *[f"  {index}: {name}" for index, name in enumerate(CLASS_NAMES)],
            "",
        ]
    )
    (output / "dataset.yaml").write_text(dataset_yaml, encoding="utf-8")
    (output / "build_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

