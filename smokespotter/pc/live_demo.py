"""Live camera -> INT8 model -> alarm.

  Laptop webcam : python pc/live_demo.py --source 0
  Android phone : python pc/live_demo.py --source http://PHONE_IP:8080/video
  Video file    : python pc/live_demo.py --source data/clip.mp4
  Simulated ESP32 does the inference: add  --esp32
Press q to quit, s to save the current frame as a hard case.
"""
import argparse
import csv
import sys
import time
from datetime import datetime
import cv2
import numpy as np
from PIL import Image
from common import CLASSES, ROOT, Alarm, Model, preprocess

ap = argparse.ArgumentParser()
ap.add_argument("--source", default="0")
ap.add_argument("--threshold", type=float, default=0.6)
ap.add_argument("--esp32", action="store_true", help="send frames to the Wokwi ESP32")
ap.add_argument("--port", default="rfc2217://localhost:4000")
args = ap.parse_args()

if args.esp32:
    from esp32_link import Esp32
    device = Esp32(args.port)
else:
    device = Model()

source = int(args.source) if args.source.isdigit() else args.source
if sys.platform == "win32" and isinstance(source, int):
    cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
else:
    cap = cv2.VideoCapture(source)
if not cap.isOpened():
    sys.exit(f"Cannot open camera source: {args.source}")

alarm = Alarm(args.threshold)
(ROOT / "logs").mkdir(exist_ok=True)
(ROOT / "data" / "hard_cases").mkdir(parents=True, exist_ok=True)
log_path = ROOT / "logs" / f"run_{datetime.now():%Y%m%d_%H%M%S}.csv"
previous, last_beep = "CLEAR", 0.0

with open(log_path, "w", newline="") as fh:
    log = csv.writer(fh)
    log.writerow(["time", *CLASSES, "inference_ms", "state"])
    while True:
        ok, frame = cap.read()
        if not ok:
            print("No more frames (video ended or camera disconnected).")
            break
        gray = preprocess(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
        p, ms = device.predict(gray)
        state = alarm.update(p)
        log.writerow([f"{datetime.now():%H:%M:%S.%f}", *[f"{v:.3f}" for v in p], f"{ms:.3f}", state])
        if state != "CLEAR":
            if state != previous:
                print(f"{datetime.now():%H:%M:%S}  ALERT: {state} detected")
            if sys.platform == "win32" and time.time() - last_beep > 1.5:
                import winsound
                winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
                last_beep = time.time()
        previous = state

        view = cv2.resize(frame, (960, int(frame.shape[0] * 960 / frame.shape[1])))
        colour = {"CLEAR": (60, 160, 60), "SMOKE": (0, 165, 255), "FIRE": (0, 0, 230)}[state]
        cv2.rectangle(view, (0, 0), (960, 50), colour, -1)
        where = "ESP32 (simulated)" if args.esp32 else "laptop"
        cv2.putText(view, f"{state}   inference {ms:.1f} ms on {where}", (12, 34),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        for i, (name, v) in enumerate(zip(CLASSES, p)):
            y = 80 + i * 32
            cv2.rectangle(view, (130, y - 16), (130 + int(250 * float(v)), y + 4), colour, -1)
            cv2.putText(view, f"{name} {v:.2f}", (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        # What the model really sees
        small = cv2.cvtColor(cv2.resize(gray, (192, 192), interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR)
        view[-192:, -192:] = small
        cv2.imshow("SmokeSpotter", view)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("s"):
            cv2.imwrite(str(ROOT / "data" / "hard_cases" / f"{datetime.now():%H%M%S}.jpg"), frame)

cap.release()
cv2.destroyAllWindows()
print("Log saved to", log_path)
