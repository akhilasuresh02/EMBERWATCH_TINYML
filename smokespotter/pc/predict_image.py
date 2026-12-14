"""Classify one image or every image in a folder.   python pc/predict_image.py path"""
import sys
from pathlib import Path
from PIL import Image
from common import CLASSES, Model, preprocess

if len(sys.argv) != 2:
    raise SystemExit("Usage: python pc/predict_image.py <image or folder>")
target = Path(sys.argv[1])
files = sorted(target.iterdir()) if target.is_dir() else [target]
model = Model()
for f in files:
    if f.suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".gif"}:
        continue
    p, ms = model.predict(preprocess(Image.open(f)))
    scores = "  ".join(f"{c}={v:.2f}" for c, v in zip(CLASSES, p))
    print(f"{f.name:30s} -> {CLASSES[p.argmax()]:8s} | {scores} | {ms:.2f} ms")
