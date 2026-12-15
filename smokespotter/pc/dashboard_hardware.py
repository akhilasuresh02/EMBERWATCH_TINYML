"""EmberWatch USB alert dashboard. Run python pc/dashboard_hardware.py --led-port COM6."""
import argparse
import io
import tempfile
from pathlib import Path
import numpy as np
import json
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import cv2
from PIL import Image, ImageOps
from common import ROOT, Alarm, Model, preprocess

ap = argparse.ArgumentParser()
ap.add_argument("--source", default=None)
ap.add_argument("--threshold", type=float, default=0.6)
ap.add_argument("--led-port", default="COM6")
ap.add_argument("--esp32", action="store_true", help="Also run inference on Wokwi")
ap.add_argument("--port", default="rfc2217://localhost:4000")
ap.add_argument("--web-port", type=int, default=5000)
ap.add_argument("--share", action="store_true")
args = ap.parse_args()
if args.esp32 and args.threshold != 0.6:
    ap.error("The Wokwi firmware uses a fixed threshold of 0.6.")

lock = threading.Lock()
latest = {"frame": None, "jpeg": None, "at": 0.0}
status = {"state": "STARTING", "p": [0, 0, 0], "ms": 0, "hits": [], "events": [],
          "threshold": args.threshold, "device": "Laptop",
          "message": "Opening camera", "updated": 0.0}


changed = threading.Condition(lock)
generation = 0
source = int(args.source) if args.source and args.source.isdigit() else args.source
status.update(mode="stream", label="Camera" if isinstance(source, int) else "Video",
              controls=not args.share, esp32=args.esp32, board=None, version=0)
if source is None:
    status.update(mode="idle", label="", state="READY", message="Choose an input to start.")
if isinstance(source, str) and Path(source).suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
    source = cv2.imread(source)
    if source is None:
        ap.error("Cannot open image")
    status.update(mode="image", label="Selected image", message="Processing image")


def select_source(mode, value, label):
    global generation, source
    with changed:
        generation += 1
        source = value
        latest.update(frame=None, jpeg=None, at=0)
        status.update(version=generation, board=None, mode=mode, label=label, state="PROCESSING", message="Waiting for prediction",
                      hits=[], p=[0, 0, 0], ms=0, updated=0)
        if mode == "idle":
            status.update(state="READY", message="Choose an input to start.", events=[])
        changed.notify_all()


def publish(version, frame):
    scale = min(1, 960 / frame.shape[1], 900 / frame.shape[0])
    small = cv2.resize(frame, None, fx=scale, fy=scale) if scale < 1 else frame
    jpeg = cv2.imencode(".jpg", small)[1].tobytes()
    with changed:
        if generation == version:
            latest.update(frame=frame, jpeg=jpeg, at=time.monotonic())
            changed.notify_all()


def camera():
    while True:
        with lock:
            version, mode, item = generation, status["mode"], source
        if mode in ("idle", "image"):
            if item is not None:
                publish(version, item)
            with changed:
                changed.wait_for(lambda: generation != version)
            continue
        cap = None
        try:
            with tempfile.TemporaryDirectory() as folder:
                path = item
                if mode == "video":
                    path = str(Path(folder) / "upload.mp4")
                    Path(path).write_bytes(item)
                cap = cv2.VideoCapture(path)
                try:
                    if isinstance(path, int):
                        if not cap.isOpened():
                            raise ValueError("No camera detected. Connect your phone as a Windows camera or plug in a webcam.")
                        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    file_input = isinstance(path, str) and "://" not in path
                    delay = 1 / (cap.get(cv2.CAP_PROP_FPS) or 25) if file_input else 0
                    frames = 0
                    while generation == version:
                        ok, frame = cap.read()
                        if not ok:
                            if frames and file_input and cap.set(cv2.CAP_PROP_POS_FRAMES, 0):
                                frames = 0
                                continue
                            raise ValueError("Cannot read input. Check the camera or choose another file.")
                        frames += 1
                        publish(version, frame)
                        with changed:
                            changed.wait_for(lambda: generation != version, timeout=delay)
                finally:
                    cap.release()
        except (ValueError, OSError, cv2.error) as exc:
            with changed:
                if generation == version:
                    latest.update(frame=None, jpeg=None)
                    changed.notify_all()
                    status.update(board=None, updated=0, state="NO SIGNAL", message=str(exc), hits=[], p=[0,0,0], ms=0)
                    changed.wait_for(lambda: generation != version, timeout=3 if mode != "video" else None)


shutdown = threading.Event()
status["usb"] = "Connecting"


def hardware_alert():
    """Refresh the ESP32-CAM watchdog, and report only acknowledged commands."""
    import serial
    while not shutdown.is_set():
        try:
            port = serial.Serial(None, 115200, timeout=0.04, write_timeout=0.5)
            port.port = args.led_port
            # Keep GPIO0 released while pulsing EN to boot the installed sketch.
            port.dtr = False
            port.rts = False
            with port as link:
                link.rts = True
                time.sleep(0.15)
                link.rts = False
                if shutdown.wait(0.7):
                    return
                last, sent_at, ack_at = None, 0, 0
                with lock:
                    status["usb"] = "Waiting for board"
                while not shutdown.is_set():
                    now = time.monotonic()
                    with lock:
                        state = status["state"]
                        valid = status["mode"] == "image" or now - latest["at"] < 3
                    command = state if valid and state in ("FIRE", "SMOKE") else "CLEAR"
                    if command != last or now - sent_at >= 0.5:
                        link.write((command + "\n").encode("ascii"))
                        if command != last:
                            ack_at = 0
                            with lock:
                                status["usb"] = "Sending " + command
                        last, sent_at = command, now
                    reply = link.readline().strip()
                    if reply == ("ACK:" + command).encode("ascii"):
                        ack_at = time.monotonic()
                        pattern = {"CLEAR": "off", "FIRE": "fast blink", "SMOKE": "slow blink"}
                        with lock:
                            status["usb"] = command + " confirmed · " + pattern[command]
                    elif not ack_at or now - ack_at > 2:
                        with lock:
                            status["usb"] = "Waiting for ACK · " + command
                link.write(b"CLEAR\n")
                link.flush()
        except (serial.SerialException, OSError) as error:
            with lock:
                status["usb"] = "Port busy or disconnected · retrying"
            print("USB:", error, flush=True)
            shutdown.wait(1)


def board_predictions():
    """Run Wokwi independently. Skip frames that arrive during a transfer."""
    board = None
    sent, done = -1, 0
    while True:
        with changed:
            changed.wait_for(lambda: (latest["frame"] is not None and latest["at"] != done)
                             or (board is not None and latest["frame"] is None and status["state"] in ("READY", "NO SIGNAL")))
            version, frame, done = generation, latest["frame"], latest["at"]
            single = status["mode"] == "image"
        try:
            if frame is None:
                board.ser.write(b"SSFX")
                board._expect("IDLE")
                sent = -1
                board.ser.close()
                board = None
                continue
            if board is None:
                from esp32_link import Esp32
                board = Esp32(args.port)
            start = time.monotonic()
            p, ms = board.predict(to_gray(frame), image=single, reset=sent != version)
            sent = version
            with lock:
                if version == generation and latest["frame"] is not None:
                    status["board"] = {"state": board.state, "p": p.tolist(), "ms": ms,
                                       "seconds": round(time.monotonic() - start, 2)}
        except (Exception, SystemExit) as exc:
            if board is not None:
                board.ser.close()
            board, sent, done = None, -1, 0
            with changed:
                if generation == version and latest["frame"] is not None:
                    status["board"] = {"state": "Unavailable", "error": str(exc)}
                    changed.wait_for(lambda: generation != version, timeout=3)


def to_gray(frame):
    return preprocess(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))


def inference():
    device = None
    last_version, done = -1, 0
    while True:
        with changed:
            changed.wait_for(lambda: latest["frame"] is not None and latest["at"] != done)
            version, frame, done = generation, latest["frame"], latest["at"]
            single = status["mode"] == "image"
        try:
            reset = version != last_version
            if reset:
                alarm = Alarm(args.threshold, k=1 if single else 3)
                previous = "CLEAR"
            if device is None:
                device = Model()
            p, ms = device.predict(to_gray(frame))
            state = alarm.update(p)
            last_version = version
            with lock:
                if generation != version or latest["frame"] is None:
                    continue
                if state != "CLEAR" and state != previous:
                    status["events"] = ([{"time": datetime.now().strftime("%H:%M:%S"), "state": state,
                                          "score": float(p[1]+p[2])}] + status["events"])[:8]
                status.update(state=state, p=p.tolist(), ms=ms, message="",
                              hits=list(map(bool, alarm.hits)), updated=time.time())
                previous = state
        except (Exception, SystemExit) as exc:
            device, last_version = None, -1
            with changed:
                if generation == version:
                    status.update(state="ERROR", message=str(exc) + " Check the local model.")
                    changed.wait_for(lambda: generation != version, timeout=3)
                    done = 0


PAGE = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")


PAGE = PAGE.replace('<div class="top" id="banner"', '<p id="usb" class="tag" style="margin-top:14px" role="status">Connecting to ESP32-CAM</p><div class="top" id="banner"')
PAGE = PAGE.replace('$("controls").hidden=!s.controls;', '$("usb").textContent="ESP32-CAM · "+s.ledPort+" · "+s.usb; $("controls").hidden=!s.controls;')
status["ledPort"] = args.led_port


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, kind, body):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if (args.share or self.headers.get("X-SmokeSpotter") != "1" or
                self.headers.get("Host") not in (f"localhost:{args.web_port}", f"127.0.0.1:{args.web_port}")):
            return self.send_error(403)
        try:
            if self.path == "/stop":
                select_source("idle", None, "")
            elif self.path == "/webcam":
                select_source("webcam", 0, "Live webcam")
            elif self.path == "/demo":
                select_source("demo", str(ROOT / "data" / "fire_demo.mp4"), "Demo video")
            elif self.path in ("/image", "/video"):
                single = self.path == "/image"
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= (12 if single else 100) * 1024**2:
                    return self.send_error(413)
                data = self.rfile.read(size)
                if single:
                    with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP", "BMP"]) as im:
                        if im.width * im.height > 24000000:
                            return self.send_error(413)
                        rgb = ImageOps.exif_transpose(im).convert("RGB")
                        frame = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2BGR)
                    select_source("image", frame, "Uploaded image")
                else:
                    if data[4:8] != b"ftyp":
                        return self.send_error(400)
                    select_source("video", data, "Uploaded video")
            else:
                return self.send_error(404)
        except (ValueError, OSError, Image.DecompressionBombError, cv2.error):
            return self.send_error(400)
        self.send("text/plain", b"OK")

    def do_GET(self):
        if self.path == "/":
            self.send("text/html; charset=utf-8", PAGE.encode())
        elif self.path == "/status":
            with lock:
                body = json.dumps(dict(status, preview=latest["jpeg"] is not None)).encode()
            self.send("application/json", body)
        elif self.path.split("?")[0] == "/video":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            try:
                while True:
                    with lock:
                        if "?" in self.path and self.path != f"/video?v={generation}":
                            return
                        jpeg = latest["jpeg"]
                    if jpeg:
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
                    time.sleep(0.045 if jpeg else 0.1)
            except (BrokenPipeError, ConnectionError):
                pass
        else:
            self.send_error(404)


threading.Thread(target=camera, daemon=True).start()
threading.Thread(target=inference, daemon=True).start()
server = ThreadingHTTPServer(("0.0.0.0" if args.share else "127.0.0.1", args.web_port), Handler)
usb = threading.Thread(target=hardware_alert, daemon=True)
usb.start()
if args.esp32:
    threading.Thread(target=board_predictions, daemon=True).start()
print(f"Open http://localhost:{args.web_port}   (Ctrl+C to stop)")
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    shutdown.set()
    usb.join(timeout=2)
    server.server_close()
