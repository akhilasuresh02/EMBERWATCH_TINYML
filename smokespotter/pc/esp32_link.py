"""Send a 96x96 frame to the ESP32 over serial and read back its prediction."""
import time
import numpy as np
import serial

CHUNK = 256


class Esp32:
    def __init__(self, port):
        self.ser = serial.serial_for_url(port, baudrate=115200, timeout=20)
        self.ser.reset_input_buffer()

    def _expect(self, prefix):
        deadline = time.time() + 30
        while time.time() < deadline:
            line = self.ser.readline().decode(errors="ignore").strip()
            if line.startswith(prefix):
                return line
            if line:
                print("[esp32]", line)
        raise SystemExit("ESP32 did not answer. Is the Wokwi simulator tab running and visible?")

    def predict(self, gray, *, image=False, reset=False):
        data = gray.tobytes()  # 9216 bytes
        self.ser.write(b"SSFI" if image else b"SSFN" if reset else b"SSFR")
        ready = self._expect("GO").split(",")
        chunk = int(ready[1]) if len(ready) == 2 else CHUNK
        if chunk <= 0 or len(data) % chunk:
            raise ValueError("Invalid ESP32 chunk size")
        for i in range(0, len(data), chunk):
            self.ser.write(data[i:i + chunk])
            self._expect("K")
        # R,<nonfire>,<smoke>,<fire>,<microseconds>,<state>
        parts = self._expect("R,").split(",")
        self.state = parts[5]
        return np.array(parts[1:4], dtype=np.float32), int(parts[4]) / 1000.0
