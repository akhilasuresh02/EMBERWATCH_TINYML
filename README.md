# EmberWatch · TinyML for Good

EmberWatch classifies images and video frames as non-fire, smoke or fire. It demonstrates early warning and climate risk education under **SDG 13, Climate Action (target 13.3)**. The laptop provides quick predictions while a simulated ESP32 independently controls three LEDs and a buzzer.

**Educational prototype.** Use certified smoke alarms. Test with recorded footage and avoid creating flames. The model can miss fires or confuse smoke with fire.

[PowerPoint](EmberWatch.pptx) · [PDF](EmberWatch.pdf) · [Three-minute video](EmberWatch.mp4) · [Training notebook](smokespotter/training/Untitled2.ipynb)

![EmberWatch dashboard](smokespotter/deck/idle.png)

## Run on Windows

From the repository root, using Python 3.12 in PowerShell, run

```powershell
cd smokespotter
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe pc\dashboard.py
```

Open [localhost:5000](http://localhost:5000). Start with **Demo video** or upload a picture from `data`. The webcam needs a camera recognized by Windows. The tested setup used uploaded images and recorded footage.

## Run with the simulated ESP32

1. Install PlatformIO IDE and Wokwi Simulator in VS Code. Complete Wokwi licensing. Open `smokespotter/esp32_sim` as the workspace.
2. Build with PlatformIO. The included header already contains the INT8 model. The verified build used Espressif 32 platform 6.10.0 and Chirale TensorFlow Lite 2.0.0.
3. Run **Wokwi: Start Simulator**. Wait for READY and keep the simulator visible. It provides an RFC2217 serial port on localhost port 4000.
4. Stop the laptop-only server with Ctrl+C. From `smokespotter`, run `.\.venv\Scripts\python.exe pc\dashboard.py --esp32`. Only one dashboard should use the port.

The Processing panel shows the separate Wokwi result. A still image triggers a decision at a combined smoke and fire score of 0.60. Streams require three hits in the last five frames. Green indicates clear, yellow indicates smoke and red indicates fire. The simulated board takes longer than the laptop and can sample different frames. Click **Stop & clear** to release the camera and reset the display.

## Training and evidence

The [Colab notebook](smokespotter/training/Untitled2.ipynb) contains training, conversion, evaluation and saved metrics. Supply your own Kaggle credentials privately in Colab to download the [forest fire, smoke and non-fire dataset](https://www.kaggle.com/datasets/amerzishminha/forest-fire-smoke-and-non-fire-image-dataset). Keep credentials out of Git. Run the cells in order. Exact duplicate removal and conflicting-label exclusion left 29,596 images. Similar scenes could still cross partitions.

| Model | Size | Test accuracy | Mean CPU time |
| --- | ---: | ---: | ---: |
| Float32 | 49.27 KiB | 88.90% (source Keras model) | 0.520 ms |
| Full INT8 | 18.95 KiB | 88.63% | 0.791 ms |

The TFLite benchmarks used one CPU thread. Wokwi took about 650 ms for inference in the recorded run. Simulation timing does not establish hardware performance.

![Confusion matrices](smokespotter/matrix.png)

To benchmark both exports independently, copy the validation and test image and label arrays from the notebook into `smokespotter/data` and run `python pc/evaluate.py` inside the environment. The original dataset and generated arrays are excluded. The runtime uses the existing model filenames for compatibility.

## Project files

- `smokespotter/pc` contains the dashboard, prediction utilities, preprocessing and serial link.
- `smokespotter/esp32_sim` contains the firmware, model header, wiring diagram and simulator configuration.
- `smokespotter/models` contains the two TFLite exports and the C header.
- `smokespotter/deck` contains presentation scripts, screenshots, narration and sample results. These are optional for inference. Slide generation uses python-pptx. Video assembly uses FFmpeg and PowerPoint slide exports.

The project uses TensorFlow, LiteRT, Pillow, OpenCV, PlatformIO, Wokwi and Chirale TFLite Micro. Claude assisted with the original kit. OpenAI Codex assisted with implementation, testing and presentation. The walkthrough uses synthetic narration.
