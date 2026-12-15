# EmberWatch

For simultaneous Wokwi inference and USB flash alerts, start the simulator, close Arduino Serial Monitor and run `python pc/dashboard_hardware.py --led-port COM7 --esp32`. Substitute the actual USB port. The laptop sends the alert state to the physical ESP32-CAM while Wokwi classifies frames independently. Omit `--esp32` for USB only.

See the [setup, simulation and evaluation guide](../README.md) for instructions. Run the Python commands from this directory.

For one image, run `python pc/predict_image.py data/fire.jpg` using the project virtual environment. For the interactive dashboard, run `python pc/dashboard.py` or add `--esp32` after starting Wokwi.
