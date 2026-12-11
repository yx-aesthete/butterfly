# Butterfly

A guided rescue capsule that a drone drops toward a person: 3D-printed airframe, a Kendryte K210 board with a camera, a custom YOLO model, and a flight simulator used to size the fins.

Personal hardware project, 2026. Code comments and file names are in Polish.

![Capsule CAD preview](kapsula/podglad.png)

## What it does

- Rides under a small drone with fins locked flat; after release it detects the drop from the IMU, opens the four fins and steers toward the target seen by the downward camera.
- Damps spin with the gyro, pauses guidance when rotation is too fast for a usable frame, and releases the servos and beeps after landing.
- Streams live telemetry (IMU, ultrasonic distance, servo angles, camera frames) to a browser control panel over USB serial.
- Ships the full model pipeline: dataset preparation, YOLOv2 training, conversion to `.kmodel` for the K210, and a guidance-oriented evaluation metric.
- Includes a 3-DOF flight simulator with Monte Carlo runs and an optimizer that picks the capsule geometry.

## How it works

```mermaid
flowchart LR
  CAM[OV2640 camera] --> YOLO[YOLOv2 on K210 KPU]
  IMU[MPU-6050] --> PHASE[Flight phase detector]
  YOLO --> MIX[Fin mixer]
  PHASE --> MIX
  MIX --> SERVO[4 fin servos]
  K210[K210 firmware] -- serial --> BRIDGE[bridge.py: serial to HTTP/SSE] --> PANEL[Browser control panel]
```

- **Firmware (MicroPython / MaixPy):** one class per sensor in `drivers/`, all pins and thresholds in a single `config.py`, apps in `apps/` (telemetry, mission, IMU logger, camera preview, SD benchmark).
- **Flight phase detector:** ground / carried / descent state machine. Free fall is treated as a one-off drop event and latched, because the accelerometer returns to ~1 g once drag balances weight. A minimum free-fall time separates real drops (300–400 ms in recordings) from bounces after landing (~100 ms). The module is plain Python, so it is replayed on the host against recorded IMU logs (`tools/test_phase.py`).
- **Fin mixer:** opposite fin pairs steer differentially; all four deflected together give a yaw moment used for rate damping (`-Kd * gyro_z`) rather than an angle controller, which would sustain oscillation in a weakly damped falling body.
- **Model:** Pascal VOC dataset scaled to 224×224, k-means anchors for a 7×7 grid, YOLOv2 (MobileNet) trained with aXeleRate (`legacy-yolov2` branch, cloned and patched by the script), compiled with `nncase` 0.2 in Docker. `4_metryka_naprowadzania.py` scores models by how often the predicted centre lands near the true centre, not by mAP, because guidance needs the target centre, not a tight box.
- **Simulation:** rigid body in the vertical plane with Barrowman aerodynamics, vision guidance at 15 fps with 100 ms latency and measurement noise, a PD law on the line-of-sight angle, and Monte Carlo CEP50/CEP90 over 300 drops. `optymalizacja_mc.py` searches geometry under mass, stability-margin, servo-torque and impact-speed limits.
- **CAD:** parametric parts in CadQuery (`kapsula2/kapsula_v22.py`) with a written design brief; every part exported to STEP and STL. Iterations v2 to v22 are kept in the folder.

![Monte Carlo results](symulacja/wyniki.png)

## Tech stack

MicroPython (MaixPy) on Sipeed Maix Bit (K210) · Python 3 (numpy, matplotlib, pyserial, OpenCV, Pillow) · TensorFlow / aXeleRate for training · nncase for `.kmodel` · CadQuery and OpenSCAD · vanilla HTML/JS for the panel and the browser simulator.

## Run it locally

No requirements file is included; install the packages a script imports (for example `pip install numpy matplotlib pyserial`).

```bash
# Control panel without hardware (synthetic telemetry), then open http://127.0.0.1:8722
python3 kapsula/tools/bridge.py --demo

# Control panel with the board connected over USB
python3 kapsula/tools/bridge.py

# Copy firmware to an SD card for autonomous runs
python3 kapsula/tools/deploy.py --list
python3 kapsula/tools/deploy.py /Volumes/<SD_CARD>

# Flight simulation and Monte Carlo
python3 symulacja/symulator_lotu.py
python3 symulacja/optymalizacja_mc.py
```

The browser simulator is a single file: open `symulator/symulator-kapsuly.html`.
Training steps are described in [`model/README.md`](model/README.md).

## Project structure

```
kapsula/     firmware for the K210, host tools (bridge, deploy, IMU recorder, tests), control panel, first OpenSCAD model
kapsula2/    CadQuery airframe v2–v22, STEP/STL exports, CAD brief
maixpy/      camera and detection experiments on the board, wiring diagrams (SVG)
model/       dataset preparation, training, kmodel conversion, guidance metric
symulacja/   3-DOF flight simulator and Monte Carlo optimizer
symulator/   interactive browser simulator
```

Not included: training images, IMU recordings and trained models (too large or third-party data).

## Status

Prototype, not maintained.

More of my work: [madejski.ai](https://madejski.ai)
