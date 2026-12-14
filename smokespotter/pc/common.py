"""Shared code: model loading, preprocessing (same steps as training) and the alert rule."""
from collections import deque
from pathlib import Path
import time
import numpy as np
from PIL import Image, ImageOps

# Order must match the label numbers used in the training notebook.
CLASSES = ["Non-fire", "Smoke", "Fire"]
ROOT = Path(__file__).resolve().parents[1]
INT8_PATH = ROOT / "models" / "SmokeSpotter_INT8.tflite"
FLOAT_PATH = ROOT / "models" / "SmokeSpotter_Float32.tflite"


def _interpreter_class():
    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError:
        from tensorflow.lite import Interpreter
    return Interpreter


def preprocess(image):
    """PIL image -> 96x96 uint8 grayscale, as in training."""
    image = ImageOps.exif_transpose(image).convert("L")
    return np.asarray(image.resize((96, 96), Image.Resampling.LANCZOS), dtype=np.uint8)


class Model:
    def __init__(self, path=INT8_PATH):
        if not Path(path).exists():
            raise SystemExit(f"Model not found: {path}\nCopy your .tflite files into the models folder.")
        self.it = _interpreter_class()(model_path=str(path), num_threads=1)
        self.it.allocate_tensors()
        self.inp = self.it.get_input_details()[0]
        self.out = self.it.get_output_details()[0]

    def predict(self, gray):
        """gray: (96,96) uint8. Returns (3 probabilities, inference time in ms)."""
        x = gray.astype(np.float32) / 255.0
        if self.inp["dtype"] == np.int8:
            scale, zero = self.inp["quantization"]
            x = np.clip(np.round(x / scale) + zero, -128, 127).astype(np.int8)
        self.it.set_tensor(self.inp["index"], x.reshape(1, 96, 96, 1))
        start = time.perf_counter()
        self.it.invoke()
        ms = (time.perf_counter() - start) * 1000
        y = self.it.get_tensor(self.out["index"])[0]
        if self.out["dtype"] == np.int8:
            scale, zero = self.out["quantization"]
            y = (y.astype(np.float32) - zero) * scale
        return y.astype(np.float32), ms


class Alarm:
    """Raise an alarm only if P(smoke)+P(fire) >= threshold in k of the last n frames."""

    def __init__(self, threshold=0.6, k=3, n=5):
        self.threshold, self.k = threshold, k
        self.hits = deque(maxlen=n)
        self.recent = deque(maxlen=n)

    def update(self, p):
        self.hits.append(float(p[1] + p[2]) >= self.threshold)
        self.recent.append(p)
        if sum(self.hits) < self.k:
            return "CLEAR"
        mean = np.mean(self.recent, axis=0)
        return "FIRE" if mean[2] > mean[1] else "SMOKE"
