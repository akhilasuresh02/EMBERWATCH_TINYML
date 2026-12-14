"""Benchmark both models and choose the alarm threshold.

Copy validation_images.npy, validation_labels.npy, test_images.npy and
test_labels.npy (from Colab) into data/, then:  python pc/evaluate.py
The threshold is chosen on VALIDATION data only; test data is reported once.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from common import CLASSES, FLOAT_PATH, INT8_PATH, ROOT, Model

DATA, OUT = ROOT / "data", ROOT / "results"
OUT.mkdir(exist_ok=True)


def load(split):
    x = np.load(DATA / f"{split}_images.npy")
    y = np.load(DATA / f"{split}_labels.npy")
    assert x.dtype == np.uint8 and x.shape[1:] == (96, 96), "expected uint8 (N,96,96)"
    return x, y


def run(model, x):
    out = [model.predict(img) for img in x]
    return np.array([p for p, _ in out]), np.array([ms for _, ms in out])


def confusion(y, pred):
    m = np.zeros((3, 3), dtype=int)
    np.add.at(m, (y, pred), 1)
    return m


def macro_f1(m):
    precision = np.diag(m) / np.maximum(m.sum(0), 1)
    recall = np.diag(m) / np.maximum(m.sum(1), 1)
    return np.mean(2 * precision * recall / np.maximum(precision + recall, 1e-9))


def alarm_rates(probs, y, t):
    fired = probs[:, 1] + probs[:, 2] >= t
    return ((~fired)[y == 2].mean(), (~fired)[y == 1].mean(), fired[y == 0].mean())


xv, yv = load("validation")
xt, yt = load("test")
lines = ["| Model | Size (KB) | Test accuracy | Macro F1 | Median latency (ms) | P95 (ms) |",
         "|---|---|---|---|---|---|"]
for name, path in [("Float32", FLOAT_PATH), ("INT8", INT8_PATH)]:
    model = Model(path)
    for img in xt[:100]:
        model.predict(img)  # warm-up
    probs, ms = run(model, xt)
    m = confusion(yt, probs.argmax(1))
    lines.append(f"| {name} | {path.stat().st_size / 1024:.2f} | {np.trace(m) / m.sum():.2%} | "
                 f"{macro_f1(m):.4f} | {np.median(ms):.4f} | {np.percentile(ms, 95):.4f} |")
    fig, ax = plt.subplots(figsize=(4.6, 4))
    ax.imshow(m, cmap="Blues")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, m[i, j], ha="center", va="center", color="white" if m[i, j] > m.max() / 2 else "black")
    ax.set_xticks(range(3), CLASSES)
    ax.set_yticks(range(3), CLASSES)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(f"{name} test confusion matrix")
    fig.tight_layout()
    fig.savefig(OUT / f"confusion_{name}.png", dpi=200)
    plt.close(fig)

val_probs, _ = run(Model(INT8_PATH), xv)
test_probs, _ = run(Model(INT8_PATH), xt)
lines += ["", "Alarm rule: alarm when P(smoke)+P(fire) >= t (validation data)", "",
          "| t | Missed fire | Missed smoke | False alarm |", "|---|---|---|---|"]
grid = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
for t in grid:
    a, b, c = alarm_rates(val_probs, yv, t)
    lines.append(f"| {t:.1f} | {a:.2%} | {b:.2%} | {c:.2%} |")
# Highest threshold that still misses at most 10% of validation fire images
ok = [t for t in grid if alarm_rates(val_probs, yv, t)[0] <= 0.10]
chosen = max(ok) if ok else min(grid)
a, b, c = alarm_rates(test_probs, yt, chosen)
lines += ["", f"Chosen threshold (validation): {chosen}" + ("" if ok else " (10% fire-miss target not reached)"),
          f"Test at this threshold, single frame: missed fire {a:.2%}, missed smoke {b:.2%}, false alarm {c:.2%}",
          f"Run the demo with: python pc/live_demo.py --threshold {chosen}"]
(OUT / "benchmark.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
