# Septoria and Rust Object-Detection Dataset Dossier

## 1. Objective

Build an image dataset for a model that locates and classifies four fungal disease types:

- `septoria`
- `stripe_rust`
- `leaf_rust`
- `black_rust`

The model should draw bounding boxes around visible disease lesions or affected regions and assign one of the four labels to each box. This is an **object-detection task**, not a binary classifier or a text-only LLM task.

Use a vision detector such as a pretrained YOLO, RT-DETR, or Faster R-CNN-style model. A multimodal LLM may later describe the detector output, but should not replace a properly evaluated detector.

## 2. Confirmed operating workflow

Images will be brought back to the computer and you will decide whether visible symptoms are:

- Septoria
- Stripe rust
- Leaf rust
- Black rust
- None of those diseases
- Too uncertain to label safely

Draw one box for each distinct visible lesion or contiguous affected region. The box class must describe what is inside it, not your best guess about the entire leaf.

Because one person will make the decisions, use a reproducible review protocol, preserve the original annotation, and periodically audit old or difficult cases for consistency. High-stakes or ambiguous examples should also be reviewed by a qualified plant pathologist when possible.

## 3. Critical data requirements

The planned 50,000 Septoria images are a strong start, but they do not by themselves teach the model to separate Septoria from stripe rust, leaf rust, and black rust.

Target at least:

- 50,000 representative Septoria-positive images.
- 15,000-50,000 stripe-rust-positive images.
- 15,000-50,000 leaf-rust-positive images.
- 15,000-50,000 black-rust-positive images.
- 10,000-20,000 healthy/no-disease images.
- A difficult `no target` set with insect damage, nutrient deficiency, necrosis, senescence, chemical injury, dirt, and similar symptoms.

The exact count is less important than independent examples, diversity, and box quality. Match all four disease classes by crop, growth stage, camera type, region, season, leaf age, and image quality.

Prioritize cases that distinguish the diseases:

- Small and large lesions.
- Early and advanced symptoms.
- Dense clusters and isolated lesions.
- Partial leaves and complete plants.
- Overlapping and neighboring lesions.
- Images containing more than one target disease.
- Clear examples of similar rust, necrotic, and chlorotic appearances.

## 4. Annotation unit

One image can contain:

- Multiple boxes.
- Multiple instances of one class.
- Different disease classes in the same image.
- No target boxes if the image is healthy or contains no target disease.
- `unresolved` status if a confident decision cannot be made.

Example:

```text
image: WHEAT_000123.jpg
box 1: septoria, x=120, y=88, width=94, height=56
box 2: stripe_rust, x=280, y=44, width=31, height=140
```

Do not assign a disease box to the entire image unless disease covers nearly the whole visible plant area. Tight boxes should include the visible symptom and a small margin, while excluding large areas of unrelated healthy tissue.

## 5. Dataset directory

```text
septoria_rust_dataset/
|-- raw/
|   `-- <original delivery batches>/
|-- images/
|   |-- train/
|   |-- validation/
|   `-- test/
|-- annotations/
|   |-- images.csv
|   |-- boxes.csv
|   |-- splits.csv
|   |-- label_changes.csv
|   `-- annotation_guidelines.md
|-- rejected/
|-- unresolved/
`-- reports/
    |-- quality_report.csv
    |-- class_box_distribution.csv
    |-- per_image_class_distribution.csv
    |-- duplicate_groups.csv
    `-- split_summary.csv
```

Use stable identifiers and keep original files immutable. Prepared images may be copied and resized, but transformations must be recorded.

## 6. Image manifest

Store one row per image in `images.csv`.

| Column | Example | Purpose |
|---|---|---|
| `image_id` | `IMG_00000001` | Stable unique identifier. |
| `relative_path` | `images/train/IMG_00000001.jpg` | Image location relative to dataset root. |
| `split` | `train` | `train`, `validation`, or `test`. |
| `annotation_status` | `confirmed` | `confirmed`, `unresolved`, or `invalid`. |
| `target_present` | `yes` | `yes`, `no`, or blank if unresolved. |
| `source_id` | `batch_07` | Collection source. |
| `group_id` | `PLANT_A17_SESSION_03` | Leakage-prevention group. |
| `plant_id` | `PLANT_A17` | De-identified plant. |
| `capture_session_id` | `SESSION_03` | Links burst or repeated captures. |
| `crop_species` | `Triticum aestivum` | Controlled crop name. |
| `growth_stage` | `flag_leaf` | Growth stage. |
| `country_region` | `Canterbury` | Coarse region only. |
| `capture_date` | `2026-10-14` | ISO date. |
| `camera_device` | `phone_model_x` | Device family. |
| `image_quality` | `accepted` | `accepted`, `review`, or `rejected`. |
| `view_type` | `leaf_close_up` | `whole_plant`, `leaf`, or `close_up`. |
| `annotator_id` | `owner_001` | Consistent pseudonymous annotator ID. |
| `reviewed_at` | `2026-12-08` | Annotation date. |
| `width_px` | `4032` | Original or transformed image width. |
| `height_px` | `3024` | Original or transformed image height. |
| `sha256` | `...` | Exact-file duplicate check. |
| `license` | `...` | Rights and permitted uses. |
| `consent_scope` | `model_training` | Authorized use. |
| `notes` | `` | Useful ambiguity or co-infection notes. |

`target_present=no` means no Septoria, stripe rust, or leaf rust is visible. Such images contain no rows in `boxes.csv`.

## 7. Bounding-box manifest

Store one row per box in `boxes.csv`.

| Column | Example | Purpose |
|---|---|---|
| `box_id` | `BOX_00000001` | Unique box identifier. |
| `image_id` | `IMG_00000001` | Link to the image. |
| `class_name` | `septoria` | `septoria`, `stripe_rust`, `leaf_rust`, or `black_rust`. |
| `class_id` | `0` | 0=Septoria, 1=stripe rust, 2=leaf rust, 3=black rust. |
| `x_min` | `120` | Left edge in pixels. |
| `y_min` | `88` | Top edge in pixels. |
| `x_max` | `214` | Right edge in pixels. |
| `y_max` | `144` | Bottom edge in pixels. |
| `confidence` | `high` | `high`, `medium`, or `low`. |
| `occluded` | `no` | `yes` if symptom is partly hidden. |
| `annotation_source` | `manual` | `manual` or `model_assisted`. |
| `annotator_id` | `owner_001` | Person responsible. |
| `review_status` | `confirmed` | `confirmed`, `provisional`, or `rejected`. |

Use absolute, zero-based pixel coordinates and make `x_max` and `y_max` refer to the exclusive outer edge. For model-specific formats such as YOLO labels, generate normalized copies from this canonical manifest rather than editing the canonical values manually.

## 8. Bounding-box rules

- Draw a separate box for each distinct lesion or contiguous symptomatic patch.
- Draw tight boxes that contain the visible diagnostic evidence.
- Include a small margin, normally a few pixels, without capturing large unrelated areas.
- Do not draw a box around a whole leaf merely because it contains one small lesion.
- Do not overlap boxes for the same lesion.
- Use overlapping boxes across classes only when two diseases are genuinely visible in the same location.
- Mark the image unresolved rather than guessing when visual evidence is insufficient.
- Keep low-confidence boxes out of final supervised training unless reviewed and confirmed.
- Leave healthy images and unrelated plant damage without boxes.
- Record co-infections using multiple disease-specific boxes.

If individual lesions merge into one continuous area, a single box may cover the merged region as long as the same class is visible throughout it. For dense disease, choose a consistent policy: box individual separated lesions or box contiguous clusters, not a mixture based on convenience.

## 9. Avoiding common label leakage

Do not let filenames, folders, collection sources, or acquisition batches reveal the answer indirectly.

Examples to avoid:

- `septoria/IMG_001.jpg` as the only source of labels.
- Keeping all Septoria images from the same camera or farm.
- Placing an image from one plant in train and a nearby frame from that plant in test.
- Cropping before boxing in a way that excludes diagnostic context.
- Using annotation colors, screenshot UI, or drawn markup in model images.

Use the CSV manifests as the source of truth.

## 10. Leakage-safe split strategy

Split by `group_id`, not by individual image:

1. All images from one plant stay in one split.
2. All images from a capture session or camera burst stay in one split.
3. Nearby repeated captures from the same field visit stay together.
4. Exact and near-duplicate images must not cross splits.

Recommended:

| Split | Share | Purpose |
|---:|---:|---|
| Train | 70-80% | Learn model parameters. |
| Validation | 10-15% | Select model, augmentation, and confidence threshold. |
| Test | 10-15% | One final independent evaluation. |

Distribute all four disease classes and healthy images across important crop, season, camera, and region groups. Include an unseen-source or unseen-region subset in the test set if possible.

## 11. Preprocessing

1. Preserve original files and coordinates.
2. Convert copied images to RGB.
3. Apply EXIF orientation consistently.
4. Strip unnecessary identifying metadata.
5. Record any crop or resize operation.
6. Transform all boxes at the same time as the image.
7. Verify transformed boxes remain inside image boundaries.
8. Use model-specific resizing and normalization only after canonical annotations are saved.

For common 640x640 detectors, letterboxing is usually preferable to distortion because it preserves lesion shape. Store canonical boxes against the canonical image size and let the framework perform its documented transformation.

Use safe augmentations such as small rotations, flips, mild scale/crop changes, and limited exposure/noise variation. Avoid augmentations that change lesion color or morphology beyond plausible camera variation. Every geometric augmentation must transform boxes and labels consistently.

## 12. Quality review

Because annotation will initially be performed by one person:

1. Begin with a pilot of 500-1,000 images.
2. Create a reference sheet with clear Septoria, stripe rust, and leaf rust examples.
3. Save unresolved examples separately.
4. Re-review a random 5-10% after the pilot and again near the end.
5. Re-review all low-confidence, overlapping, co-infected, and early-stage cases.
6. Where possible, obtain plant-pathology review for the reference set and a stratified audit sample.
7. Measure consistency by re-annotating a blind subset and comparing box class and overlap.

Track changes in `label_changes.csv`, including changed classes, coordinates, reasons, and reviewer identity. Never overwrite annotation history.

## 13. Quality gates

Do not train until:

- Every `image_id` in `boxes.csv` exists in `images.csv`.
- Every box has valid coordinates: `0 <= x_min < x_max <= width` and the same for y.
- Every box uses one of the four approved classes.
- Confirmed healthy/no-target images contain no target boxes.
- Unresolved images are excluded from supervised training.
- No `group_id` crosses splits.
- No exact or near-duplicate image crosses splits.
- All transformed images and boxes have matching dimensions.
- Test annotations are frozen before model selection.
- Train and validation represent every class across the important conditions.
- Tiny, empty, or corrupted boxes are rejected.
- The use of all images is permitted for model training.

## 14. Model evaluation

Use object-detection metrics, not image-classification accuracy:

- Mean average precision at IoU 0.50 (`mAP50`).
- Mean average precision from IoU 0.50 to 0.95 (`mAP50-95`).
- Per-class AP50 and AP50-95.
- Precision and recall at the selected confidence threshold.
- Precision and recall for Septoria specifically.
- False detections on healthy and unrelated-damage images.
- Confusion matrix for detected objects, including missed objects.
- Performance for small, medium, and large boxes.
- Results sliced by crop, growth stage, camera, season, region, and image quality.

Report failures where:

- Septoria is mistaken for either rust.
- Stripe rust is mistaken for leaf rust or Septoria.
- Leaf rust is mistaken for stripe rust or Septoria.
- Healthy/no-target images receive disease boxes.
- Early, small, occluded, or co-infected lesions are missed.

Choose the confidence threshold from validation data according to the required balance between missed disease and false alarms. Keep the test threshold fixed afterward.

## 15. Phased plan

### Phase 1: pilot

Annotate 500-1,000 images containing:

- Clear examples of each disease.
- Difficult lookalike conditions.
- Healthy images.
- Multi-lesion and co-infection examples.

Verify the class definitions and bounding policy before scaling.

### Phase 2: coverage expansion

Expand only after the pilot. Use coverage reports to identify missing disease severities, crop stages, devices, regions, and seasons.

### Phase 3: full annotation

Maintain the same class IDs and coordinate convention throughout. Do not combine annotation software exports until coordinates and class mapping have been validated.

### Phase 4: test lock

Freeze the test image list and boxes, hash the manifests, train/select on train and validation only, and evaluate once.

## 16. Versioning

Record each release:

```text
dataset_name: septoria-rust-detection
dataset_version: v1.0.0
annotation_guideline_version: 1.0
class_0: septoria
class_1: stripe_rust
class_2: leaf_rust
class_3: black_rust
coordinate_convention: zero-based x_min/y_min/x_max/y_max, exclusive max
images_manifest_sha256: ...
boxes_manifest_sha256: ...
split_policy: group_id
license_summary: ...
```

The key deployment labels are fixed as Septoria, stripe rust, and leaf rust unless the product requirements explicitly change.
