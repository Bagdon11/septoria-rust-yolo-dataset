# Bounding-Box Annotation Guidelines

## Approved classes

| Class ID | `class_name` | Meaning |
|---:|---|---|
| 0 | `septoria` | Visible Septoria lesion or affected region. |
| 1 | `stripe_rust` | Visible stripe-rust lesion or affected region. |
| 2 | `leaf_rust` | Visible leaf-rust lesion or affected region. |
| 3 | `black_rust` | Visible black-rust lesion or affected region. |

Do not label from the filename, source folder, or expectation about the field. Label only visible diagnostic evidence. Use crop-specific diagnostic criteria rather than assuming all spots or pustules belong to one of the target diseases.

## Decision process

1. Inspect the entire image.
2. Confirm that it is an eligible plant image.
3. Identify visible Septoria, stripe rust, leaf rust, or black rust.
4. Draw one box around each distinct lesion or contiguous affected region.
5. Assign the class and confidence.
6. Mark occlusion where the symptom is partly hidden.
7. Mark unresolved instead of guessing.
8. Mark the image `target_present=no` when none of the four diseases is visible.

## Box placement

- Use tight boxes with a small diagnostic margin.
- Keep the visible symptom inside the box.
- Exclude large unrelated healthy areas.
- Keep boxes within image boundaries.
- Do not draw multiple boxes for the same lesion.
- Do not draw a whole-leaf box when only a small lesion is affected.
- For a merged area with one disease, one box may cover the contiguous cluster.
- For multiple visibly different lesions, use separate boxes.

Coordinates are zero-based absolute pixels:

- `x_min`: left edge.
- `y_min`: top edge.
- `x_max`: exclusive right edge.
- `y_max`: exclusive bottom edge.

## Confidence

- `high`: Diagnostic appearance is clear.
- `medium`: Likely, but some evidence is limited.
- `low`: Should be re-reviewed or excluded unless expert-reviewed.

An image or box that cannot be decided safely must be marked unresolved. It must not be reassigned to a convenient class to maintain balance.

## Healthy and unrelated damage

Healthy images and unrelated symptoms receive no disease boxes. They are background/negative examples, not a `non_disease` object class. Examples include insect damage, holes, nutrient deficiency, chemical injury, senescence, and dirt when none of the target diseases is visible.

An image without target disease must have `target_present=no`.

## Multiple diseases

If Septoria and one or more rusts are visibly present, annotate each with disease-specific boxes. If one location genuinely contains visually separable evidence of multiple target diseases, use multiple boxes and record the co-infection in notes.

## Consistency checks

- Re-review difficult and low-confidence annotations.
- Recheck a blind random sample periodically.
- Record all class or coordinate changes in the annotation audit log.
- Keep the exact class IDs stable: 0=Septoria, 1=stripe rust, 2=leaf rust, 3=black rust.
- Never move related burst images into different splits.
