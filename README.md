# Septoria, Stripe Rust, Leaf Rust, and Black Rust YOLO Dataset

Ready-to-use repository structure for annotating images and training a YOLO object detector.

## Four fixed detection classes

| YOLO class ID | Name |
|---:|---|
| 0 | `septoria` |
| 1 | `stripe_rust` |
| 2 | `leaf_rust` |
| 3 | `black_rust` |

Healthy plants and unrelated symptoms are deliberately **not a fifth object class**. They must receive **no bounding boxes** and appear as negative/background examples. A `non_disease` object box would usually mean drawing an arbitrary whole-leaf region, which has no consistent lesion boundary and can teach YOLO to report healthy leaves as objects.

## Recommended annotation software

Use **CVAT** in a browser:

1. Create a project/task.
2. Upload the original images.
3. Create exactly four rectangle labels: `septoria`, `stripe_rust`, `leaf_rust`, and `black_rust`.
4. Draw a tight rectangle around each disease lesion or contiguous affected region.
5. Add severity as an optional CVAT attribute: `low`, `medium`, or `high`.
6. Mark healthy/unrelated-damage images as having no boxes.
7. Do not guess. Place unresolved images in a separate task or reject them from training.
8. Export in **Ultralytics YOLO Detection 1.0** format for training.

CVAT's YOLO export contains disease boxes but normally does not carry severity attributes. Keep the CVAT project/XML backup if severity must be retained. YOLO trains the four disease classes; it will not predict severity unless severity is represented as additional classes or a second model is trained.

## Setup

This repository is pinned to **Python 3.10**. It does not install, replace, or modify a system Python. The commands below create a project-local environment named `.venv`, which leaves Python used by RStudio untouched.

On a machine where Python 3.10 is installed, run from PowerShell in this folder:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`python --version` should report Python 3.10.x. The `.venv` folder is ignored by Git.

In RStudio, continue using the existing interpreter configured for RStudio. Do not point RStudio at this project environment unless that is an intentional change. If Python is unavailable through RStudio's `reticulate` integration, configure that tool separately without uninstalling or overwriting the existing RStudio environment.

For NVIDIA GPU training, install a CUDA-enabled PyTorch build appropriate for the machine before running training. CPU training works for validation but is usually too slow for a 50,000-image project.

## Arrange a CVAT YOLO export

Extract the export and arrange the incoming folder as follows:

```text
data/
`-- incoming/
    |-- images.csv
    |-- images/
    |   |-- 0001.jpg
    |   `-- ...
    `-- labels/
        |-- 0001.txt
        `-- ...
```

A CVAT export often uses `obj_train_data`. Copy or move its images and `.txt` files into the two folders above. Start `images.csv` from [images_manifest_template.csv](images_manifest_template.csv).

Every confirmed image needs:

- A unique `image_id`
- `relative_path` inside `data/incoming/images`
- A stable `group_id`
- `annotation_status=confirmed`

Use the same `group_id` for every frame from the same plant, camera burst, or capture session. This prevents related images from crossing training and test splits.

An unresolved, invalid, or duplicate row can stay in the manifest with a different `annotation_status`; it will not be copied into the processed dataset. Record non-disease images as `target_present=no` with an empty matching YOLO label file.

## Build the dataset

```powershell
python scripts\build_dataset.py
```

The script:

- Refuses missing or invalid `group_id` values
- Validates YOLO classes and normalized coordinates
- Keeps `target_present=no` images label-free
- Splits by `group_id` into 70% train, 15% validation, and 15% test
- Copies images and labels into `data/processed`
- Writes `data/processed/dataset.yaml`
- Writes `splits.csv` and `build_summary.json`

Review the split summary before training. The generated folders are Git-ignored. The builder permits the clone's empty placeholder files; it refuses to overwrite a processed dataset that contains generated data.

Validate the generated dataset:

```powershell
python scripts\validate_dataset.py
```

## Train

```powershell
python scripts\train.py
```

Default settings start from `yolo11n.pt`, train for up to 100 epochs, and require an NVIDIA GPU. Adjust model size, batch, workers, and device in [scripts/train.py](scripts/train.py) or [configs/train.yaml](configs/train.yaml) for the target machine.

Keep the final test set untouched while selecting the model and confidence threshold.

## Repository and image storage

GitHub should contain:

- Documentation and annotation rules
- CSV templates
- Dataset-building and training scripts
- Requirements and sample configuration

GitHub should **not** normally contain the original 50,000-image collection. `.gitignore` excludes `data/incoming` and `data/processed`. Store originals and annotation exports on encrypted/shared project storage with backups; keep manifests, hashes, licensing information, and dataset version records in Git.

## Before large-scale annotation

Annotate a 500-1,000 image pilot first. Include all four disease classes, healthy/non-disease examples, early symptoms, difficult lookalikes, and several camera/field conditions. Run the builder and validator, inspect the boxes, then train a pilot model before annotating everything.

See [SEPTORIA_DATASET_DOSSIER.md](SEPTORIA_DATASET_DOSSIER.md) and [annotation_guidelines.md](annotation_guidelines.md) for the full protocol.

