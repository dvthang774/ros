import random
import shutil
from pathlib import Path
from ultralytics import YOLO

SOURCE_DIR = Path("dataset/skeleton")
DATASET_SPLIT_DIR = Path("dataset_split")
CLASSES = ["forward", "backward", "left", "right", "stop", "grasp", "release", "autonomous"]

TRAIN_RATIO, VAL_RATIO, TEST_RATIO = 0.60, 0.2, 0.2
RANDOM_SEED = 42

MODEL_NAME = "yolo26n-cls.pt"
MAX_EPOCHS, PATIENCE = 300, 30
IMAGE_SIZE, BATCH_SIZE = 224, 16

PROJECT_DIR = "runs/classify/runs/gesture"
RUN_NAME = "yolo26n_cls_8_gestures"

def split_sessions(sessions):
    sessions = sessions.copy()
    random.shuffle(sessions)

    total = len(sessions)
    train_c, val_c = int(total * TRAIN_RATIO), int(total * VAL_RATIO)
    test_c = total - train_c - val_c

    if any(c < 1 for c in (train_c, val_c, test_c)):
        raise ValueError(f"...")

    return sessions[:train_c], sessions[train_c:train_c + val_c], sessions[train_c + val_c:]

def create_dataset_split():
    random.seed(RANDOM_SEED)

    if DATASET_SPLIT_DIR.exists():
        shutil.rmtree(DATASET_SPLIT_DIR)

    for split in ["train", "val", "test"]:
        for class_name in CLASSES:
            (DATASET_SPLIT_DIR / split / class_name).mkdir(parents=True, exist_ok=True)

    for class_name in CLASSES:
        sessions = sorted([d for d in (SOURCE_DIR / class_name).iterdir() if d.is_dir()])
        train_s, val_s, test_s = split_sessions(sessions)

        def copy_session(session_dir, split_name):
            images = [f for f in session_dir.iterdir() if f.suffix.lower() in [".jpg", ".jpeg", ".png"]]
            dest = DATASET_SPLIT_DIR / split_name / class_name
            for img in images: shutil.copy2(img, dest / img.name)
            return len(images)

        tr_c = sum(copy_session(s, "train") for s in train_s)
        v_c = sum(copy_session(s, "val") for s in val_s)
        ts_c = sum(copy_session(s, "test") for s in test_s)

        print(f"{class_name:12s} | train = {tr_c:4d} | val = {v_c:4d} | test = {ts_c:4d}")

def train_yolo():
    model = YOLO(MODEL_NAME)
    return model.train(data=str(DATASET_SPLIT_DIR), epochs=MAX_EPOCHS, patience=PATIENCE, imgsz=IMAGE_SIZE, batch=BATCH_SIZE, seed=RANDOM_SEED, project=PROJECT_DIR, name=RUN_NAME, exist_ok=True, pretrained=True, save=True)

def validate_model():
    best_model_path = Path(PROJECT_DIR) / RUN_NAME / "weights" / "best.pt"

    if not best_model_path.exists():
        raise FileNotFoundError("Không tìm thấy best.pt")

    print(f"Best model: {best_model_path}")
    best_model = YOLO(str(best_model_path))

    metrics = best_model.val(data=str(DATASET_SPLIT_DIR), split="val", imgsz=IMAGE_SIZE, batch=BATCH_SIZE, project="runs/classify/evaluation_yolo", name="val", exist_ok=True)

    if hasattr(metrics, 'top1'):
        print(f"\nTop-1 Accuracy: {metrics.top1:.4f} | Top-5 Accuracy: {metrics.top5:.4f}")

    return best_model

def test_model(best_model):
    metrics = best_model.val(data=str(DATASET_SPLIT_DIR), split="test", imgsz=IMAGE_SIZE, batch=BATCH_SIZE, project="runs/classify/evaluation_yolo", name="test", exist_ok=True)

    if hasattr(metrics, 'top1'):
        print(f"\nTest Top-1 Accuracy: {metrics.top1:.4f} | Test Top-5 Accuracy: {metrics.top5:.4f}")

def main():
    best_model = validate_model()
    test_model(best_model)

if __name__ == "__main__":
    main()