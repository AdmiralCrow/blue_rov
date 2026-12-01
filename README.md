# BlueROV Instruction Manual

Complete guide for setting up, configuring, and operating the BlueROV using the `blue_rov` Python package. This covers hardware preparation, software installation, network configuration, and programmatic control of movement, camera, gripper, lights, and sonar.

---

## Table of Contents

- [1. Hardware Overview](#1-hardware-overview)
- [2. Prerequisites](#2-prerequisites)
- [3. Software Installation](#3-software-installation)
  - [3.1 Clone the Repository](#31-clone-the-repository)
  - [3.2 Install Python Dependencies](#32-install-python-dependencies)
  - [3.3 Install GStreamer (Video Pipeline)](#33-install-gstreamer-video-pipeline)
  - [3.4 Install QGroundControl](#34-install-qgroundcontrol)
- [4. Network and IP Configuration](#4-network-and-ip-configuration)
- [5. Pre-Flight Checklist](#5-pre-flight-checklist)
- [6. Connecting to the ROV](#6-connecting-to-the-rov)
  - [6.1 Finding Your Connection Parameters](#61-finding-your-connection-parameters)
  - [6.2 Establishing the Connection](#62-establishing-the-connection)
- [7. Arming and Disarming](#7-arming-and-disarming)
- [8. Movement Controls](#8-movement-controls)
  - [8.1 Axis Reference](#81-axis-reference)
  - [8.2 Sending Movement Commands](#82-sending-movement-commands)
  - [8.3 Helper Pattern: Timed Moves](#83-helper-pattern-timed-moves)
- [9. Camera and Video](#9-camera-and-video)
  - [9.1 Retrieving Single Frames](#91-retrieving-single-frames)
  - [9.2 Live Video Stream](#92-live-video-stream)
  - [9.3 Camera Tilt (Gimbal)](#93-camera-tilt-gimbal)
- [10. Lights](#10-lights)
- [11. Gripper](#11-gripper)
- [12. Reading ROV State (Telemetry)](#12-reading-rov-state-telemetry)
- [13. Sonar](#13-sonar)
- [14. Full Example: End-to-End Mission](#14-full-example-end-to-end-mission)
- [15. Troubleshooting](#15-troubleshooting)
- [16. API Quick Reference](#16-api-quick-reference)

---

## 1. Hardware Overview

The BlueROV2 system consists of:

| Component | Description |
|---|---|
| **BlueROV2** | The underwater vehicle with thrusters, camera, lights, and optional gripper. |
| **FXTI (Fathom-X Tether Interface)** | The small blue box that converts the tether's signal to Ethernet. Connects the ROV to your topside computer. |
| **Tether** | The cable running between the ROV and the FXTI. |
| **Companion Computer (topside)** | Your Ubuntu-based laptop or desktop that runs the control software. |
| **Pixhawk Autopilot** | The flight controller inside the ROV that executes MAVLink commands. |
| **Gripper (optional)** | A Blue Robotics gripper attached to an auxiliary servo output. |

---

## 2. Prerequisites

- **Operating System**: Ubuntu-based Linux distribution (tested on Ubuntu 20.04/22.04).
- **Python**: Python 3.8 or later.
- **Network**: Ethernet port on your companion computer (or a USB-to-Ethernet adapter).
- **BlueROV2**: Fully assembled, with batteries charged and tether connected.

---

## 3. Software Installation

### 3.1 Clone the Repository

```bash
git clone https://github.com/FIU-MoRA-Lab/BlueroboticsROV.git blue_rov
cd blue_rov
```

### 3.2 Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

This installs:
- `numpy` — array handling for camera frames
- `opencv-python` / `opencv-contrib-python` — image processing and display
- `PyGObject` — Python bindings for GStreamer
- `pymavlink` — MAVLink protocol library for autopilot communication

### 3.3 Install GStreamer (Video Pipeline)

The BlueROV streams its camera feed over UDP using H.264 via GStreamer.

**Step 1 — Install GStreamer core:**
```bash
sudo apt-get install gstreamer-1.0
sudo apt-get install gstreamer1.0-dev
```

**Step 2 — Install Python GObject Introspection bindings:**
```bash
sudo apt-get install python3-gi python-gst-1.0
sudo apt-get install libgirepository1.0-dev
sudo apt-get install libcairo2-dev gir1.2-gstreamer-1.0
```

**Step 3 — Install Python packages for GStreamer:**
```bash
pip install pycairo
pip install PyGObject
```

**Step 4 — Verify installation:**
```bash
python3 -c "import gi; gi.require_version('Gst', '1.0'); \
gi.require_version('GstApp', '1.0'); \
gi.require_version('GstVideo', '1.0'); \
gi.require_version('GstBase', '1.0')"
```

If this runs without errors, GStreamer is ready.

### 3.4 Install QGroundControl

QGroundControl is used for initial ROV configuration, firmware updates, servo mapping, and as a backup control interface. You don't need it running while using this Python package (in fact, you must close it), but you need it for initial setup.

**Step 1 — Install system dependencies (run once):**
```bash
sudo usermod -a -G dialout $USER
sudo apt-get remove modemmanager -y
sudo apt install gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl -y
sudo apt install libfuse2 -y
sudo apt install libxcb-xinerama0 libxkbcommon-x11-0 libxcb-cursor0 -y
```

**Step 2 — Download and make executable:**
```bash
wget https://s3.amazonaws.com/downloads.bluerobotics.com/QGC/latest/QGroundControl.AppImage
chmod +x ./QGroundControl.AppImage
```

**Step 3 — Run:**
```bash
./QGroundControl.AppImage
```

---

## 4. Network and IP Configuration

Before connecting to the ROV, your companion computer must be on the same subnet.

1. Power on the BlueROV.
2. Connect the FXTI to your computer via Ethernet.
3. Configure your Ethernet interface:
   - **IP Address**: `192.168.2.1`
   - **Subnet Mask**: `255.255.255.0`
   - **Gateway**: leave blank

   On Ubuntu you can do this through **Settings → Network → Wired → IPv4** (set to Manual) or via the command line:
   ```bash
   sudo ip addr add 192.168.2.1/24 dev <your-ethernet-interface>
   sudo ip link set <your-ethernet-interface> up
   ```
   Replace `<your-ethernet-interface>` with your interface name (e.g., `eth0`, `enp0s25`). Find it with `ip link show`.

4. **Verify the connection** — the ROV's companion computer lives at `192.168.2.2`:
   ```bash
   ping 192.168.2.2
   ```
   You should see replies. If not, check your cable, FXTI, and IP settings.

5. **Access the ROV's web interface** at [http://192.168.2.2](http://192.168.2.2) to verify video endpoints and MAVLink ports.

---

## 5. Pre-Flight Checklist

Before running any control scripts:

- [ ] BlueROV is powered on and tether is connected through the FXTI.
- [ ] Companion computer IP is set to `192.168.2.1/24`.
- [ ] `ping 192.168.2.2` succeeds.
- [ ] **QGroundControl is CLOSED.** QGC binds to the same MAVLink port and will conflict with your Python script. Always close it before running code.
- [ ] Verify connection parameters at [http://192.168.2.2/vehicle/endpoints](http://192.168.2.2/vehicle/endpoints) (MAVLink IP/port) and [http://192.168.2.2/vehicle/video-manager](http://192.168.2.2/vehicle/video-manager) (camera port).

---

## 6. Connecting to the ROV

### 6.1 Finding Your Connection Parameters

| Parameter | Where to find it | Default |
|---|---|---|
| `rov_ip` | GCS Client Link at `http://192.168.2.2/vehicle/endpoints` | `192.168.2.1` |
| `rov_port` | GCS Client Link at `http://192.168.2.2/vehicle/endpoints` | `14550` |
| `camera_port` | `http://192.168.2.2/vehicle/video-manager` | `5600` |
| `gripper_servo_n` | QGroundControl servo output configuration | `1` or `2` |
| `lights_servo_n` | QGroundControl servo output configuration | `13` |

### 6.2 Establishing the Connection

The recommended way to use the ROV is with a context manager (`with` block). This automatically connects, sets up the gripper and camera, and safely disarms and disconnects when done:

```python
from BlueROV import BlueROV

rov = BlueROV(
    rov_ip='192.168.2.1',
    rov_port='14550',
    gripper_servo_n=2,
    lights_servo_n=13,
    camera_port=4777
)

with rov:
    # The ROV is now connected, camera is streaming,
    # gripper is initialized, and gimbal is centered.
    
    rov.arm()
    # ... do your operations ...
    rov.disarm()

# On exit: gimbal resets, lights off, ROV disarmed, connection closed.
```

**What the context manager does on entry (`__enter__`):**
1. Connects to the autopilot via MAVLink (waits for heartbeat).
2. Initializes the gripper on the configured servo.
3. Starts the GStreamer video pipeline for the camera.
4. Centers the camera gimbal.

**What the context manager does on exit (`__exit__`):**
1. Centers the camera gimbal.
2. Turns off the lights.
3. Disarms the ROV.
4. Closes the MAVLink connection.

You can also connect manually if you need more control:

```python
rov = BlueROV()
rov.connect()                          # MAVLink connection
rov.set_gripper_connect(servo_n=2)     # Initialize gripper
rov.camera = camera.Video(ip_address=rov.rov_ip, port=rov.camera_port)  # Start camera
```

---

## 7. Arming and Disarming

The ROV must be **armed** before it will respond to movement commands. Arming enables the thrusters.

```python
rov.arm()       # Enables motors — the ROV will respond to move() commands
rov.disarm()    # Disables motors — safe for handling
```

- `arm()` blocks until the autopilot confirms the motors are armed.
- `disarm()` blocks until the autopilot confirms the motors are disarmed.
- **Always disarm when finished.** The context manager handles this automatically if you use the `with` block.

---

## 8. Movement Controls

### 8.1 Axis Reference

```
        +X (forward)
          ↑
          |
-Y ← ----+---→ +Y (right)
(left)    |
          ↓
        -X (backward)

+Z = ascend (up)
-Z = descend (down)

+yaw = rotate clockwise
-yaw = rotate counterclockwise
```

All values are percentages of thrust, ranging from **-100 to 100** (clipped to ±90 internally for safety).

### 8.2 Sending Movement Commands

```python
rov.move(x, y, z, yaw)
```

| Argument | Axis | Range | Description |
|---|---|---|---|
| `x` | Forward/Backward | -100 to 100 | Positive = forward |
| `y` | Left/Right | -100 to 100 | Positive = right |
| `z` | Up/Down | -100 to 100 | Positive = up, negative = down |
| `yaw` | Rotation | -100 to 100 | Positive = clockwise |

**Examples:**
```python
rov.move(50, 0, 0, 0)     # Move forward at 50% thrust
rov.move(0, 0, 0, 0)      # Stop all movement (neutral)
rov.move(0, -30, 0, 0)    # Strafe left at 30% thrust
rov.move(0, 0, 40, 0)     # Ascend at 40% thrust
rov.move(0, 0, -40, 0)    # Descend at 40% thrust
rov.move(0, 0, 0, 25)     # Rotate clockwise at 25% thrust
rov.move(30, 0, 0, 10)    # Move forward while turning clockwise
```

**Important:** `move()` sends a single command. The ROV will continue at that thrust until you send another command. To stop, send `rov.move(0, 0, 0, 0)`.

### 8.3 Helper Pattern: Timed Moves

To move for a specific duration and then stop:

```python
import time

def hold_move(rov, x=0, y=0, z=0, yaw=0, duration=0.0):
    """Send a move command, hold it for 'duration' seconds, then stop."""
    rov.move(x, y, z, yaw)
    time.sleep(duration)
    rov.move(0, 0, 0, 0)

# Go forward for 3 seconds at 50% thrust
hold_move(rov, x=50, duration=3.0)

# Descend for 4 seconds at 40% thrust
hold_move(rov, z=-40, duration=4.0)

# Rotate clockwise for 18 seconds (approximately 360°)
hold_move(rov, yaw=20, duration=18.0)
```

---

## 9. Camera and Video

The BlueROV streams video over UDP using H.264, received through a GStreamer pipeline. The camera initializes automatically when using the context manager.

### 9.1 Retrieving Single Frames

```python
frame, ret = rov.get_image()

if ret:
    # frame is a numpy array in BGR format (height × width × 3)
    print(f"Frame shape: {frame.shape}")
else:
    print("No frame available yet")
```

- `frame`: a `numpy.ndarray` in BGR color format, or `None` if no frame is ready.
- `ret`: `True` if a frame was successfully retrieved.

The first few calls after startup may return `None` while the pipeline initializes. Poll until a frame arrives:

```python
frame, ret = rov.get_image()
while not ret:
    frame, ret = rov.get_image()
    time.sleep(0.02)
```

### 9.2 Live Video Stream

To display a live video window, run the camera in a separate thread:

```python
import cv2
import threading
import time

VIDEO_RUNNING = True

def video_loop(rov):
    global VIDEO_RUNNING
    while VIDEO_RUNNING:
        frame, ret = rov.get_image()
        if ret:
            cv2.imshow('BlueROV Camera', frame)
            cv2.waitKey(20)
    cv2.destroyAllWindows()

# Start the video thread
thread = threading.Thread(target=video_loop, args=(rov,))
thread.daemon = True
thread.start()

# ... do other ROV operations ...

# When done, stop the video thread
VIDEO_RUNNING = False
thread.join()
```

### 9.3 Camera Tilt (Gimbal)

The camera gimbal supports tilt (up/down). Roll and pan are not currently functional.

```python
rov.look_at(tilt=0)      # Center (forward)
rov.look_at(tilt=45)     # Look up (maximum)
rov.look_at(tilt=-45)    # Look down (maximum)
```

| Argument | Range | Description |
|---|---|---|
| `tilt` | -45 to 45 | Degrees. 0 = forward, positive = up, negative = down |
| `roll` | — | Not implemented |
| `pan` | — | Not implemented |

**Smooth tilt sweep example:**
```python
import time

# Sweep the camera upward
for angle in range(0, 50, 5):
    rov.look_at(tilt=angle)
    time.sleep(0.5)

# Sweep back down
for angle in range(45, -50, -5):
    rov.look_at(tilt=angle)
    time.sleep(0.5)

# Return to center
rov.look_at(tilt=0)
```

---

## 10. Lights

The BlueROV has controllable LED lights. Intensity is set as a percentage.

```python
rov.set_lights(100)   # Full brightness
rov.set_lights(50)    # Half brightness
rov.set_lights(0)     # Off
```

| Argument | Range | Description |
|---|---|---|
| `intensity` | 0 to 100 | Percentage of maximum brightness |

Internally, this maps to a PWM signal (1100 = off, 1500 = full) sent to the lights servo.

---

## 11. Gripper

If your BlueROV has a Blue Robotics gripper installed, it is controlled via an auxiliary servo output.

```python
rov.open_gripper()    # Open the gripper (max PWM)
rov.close_gripper()   # Close the gripper (min PWM)
```

**Finding the correct servo number:** The gripper servo number varies between ROVs. Common values are `1` or `2`. You can identify it by:

1. Opening QGroundControl.
2. Going to Vehicle Setup → Parameters → Servo Output.
3. Checking which AUX output the gripper is wired to.
4. Alternatively, run the gripper test script which cycles through servo 0–19:
   ```bash
   python helpers/gripper.py
   ```
   Watch which servo number causes the gripper to move.

Set the correct servo number when creating the ROV instance:
```python
rov = BlueROV(gripper_servo_n=2)  # Adjust based on your hardware
```

---

## 12. Reading ROV State (Telemetry)

The ROV reports telemetry data via MAVLink messages. Use `get_state()` to read it.

```python
# Get the next available MAVLink message (any type)
state = rov.get_state()
print(state)

# Get a specific message type
attitude = rov.get_state(type='ATTITUDE')
print(attitude)
# Example output: {'roll': 0.01, 'pitch': -0.02, 'yaw': 1.57, ...}
```

Common MAVLink message types:

| Type | Description |
|---|---|
| `HEARTBEAT` | Connection alive indicator |
| `ATTITUDE` | Roll, pitch, yaw angles |
| `GLOBAL_POSITION_INT` | GPS position (if available) |
| `SYS_STATUS` | Battery voltage, current, remaining capacity |
| `SCALED_PRESSURE` | Depth/pressure sensor readings |
| `VFR_HUD` | Heading, speed, altitude, climb rate |
| `RAW_IMU` | Raw accelerometer, gyroscope, magnetometer |

**Note:** `get_state()` blocks until a matching message arrives. If you request a type that the ROV doesn't send frequently, this call may hang.

---

## 13. Sonar

> **Status: Not yet implemented in this codebase.**

The BlueROV2 can be equipped with a Blue Robotics Ping sonar (single-beam echosounder) or a Ping360 scanning sonar for obstacle detection and distance measurement.

**For future integration**, the typical approach is:

1. **Install the Ping library:**
   ```bash
   pip install bluerobotics-ping
   ```

2. **Connect to the Ping sonar** (usually available via the ROV's companion computer at `192.168.2.2` on a UDP port, commonly `9090` for Ping1D or `9092` for Ping360):
   ```python
   from brping import Ping1D
   
   sonar = Ping1D()
   sonar.connect_udp("192.168.2.2", 9090)
   
   if sonar.initialize():
       data = sonar.get_distance()
       print(f"Distance: {data['distance']} mm")
       print(f"Confidence: {data['confidence']}%")
   ```

3. **For Ping360 scanning sonar:**
   ```python
   from brping import Ping360
   
   sonar = Ping360()
   sonar.connect_udp("192.168.2.2", 9092)
   sonar.initialize()
   
   # Get a single angular reading
   data = sonar.transmitAngle(0)  # Angle in gradians (0-399)
   ```

4. **Check sonar availability** at [http://192.168.2.2/vehicle/sensor](http://192.168.2.2/vehicle/sensor) on the companion computer web interface.

Sonar integration into the `BlueROV` class is planned for a future update. Check the repository for updates.

---

## 14. Full Example: End-to-End Mission

This example demonstrates a complete mission: connect, start video, control lights, move, use the gripper, and disconnect.

```python
from BlueROV import BlueROV
import time
import cv2
import threading

VIDEO_RUNNING = True

def video_loop(rov):
    global VIDEO_RUNNING
    while VIDEO_RUNNING:
        frame, ret = rov.get_image()
        if ret:
            cv2.imshow('BlueROV Camera', frame)
            cv2.waitKey(20)
    cv2.destroyAllWindows()

print("Close QGroundControl if it's open!")

rov = BlueROV(
    rov_ip='192.168.2.1',
    rov_port='14550',
    gripper_servo_n=2,
    lights_servo_n=13,
    camera_port=4777         # Check at http://192.168.2.2/vehicle/video-manager
)

with rov:
    # Start live video
    thread = threading.Thread(target=video_loop, args=(rov,))
    thread.daemon = True
    thread.start()

    # Turn on lights
    rov.set_lights(100)
    time.sleep(1)

    # Arm the ROV
    rov.arm()
    time.sleep(1)

    # Move forward for 2 seconds
    rov.move(50, 0, 0, 0)
    time.sleep(2)
    rov.move(0, 0, 0, 0)

    # Descend for 3 seconds
    rov.move(0, 0, -40, 0)
    time.sleep(3)
    rov.move(0, 0, 0, 0)

    # Look down with the camera
    rov.look_at(tilt=-30)
    time.sleep(2)

    # Open the gripper
    rov.open_gripper()
    time.sleep(1)

    # Close the gripper
    rov.close_gripper()
    time.sleep(1)

    # Return camera to center
    rov.look_at(tilt=0)

    # Read telemetry
    state = rov.get_state()
    print(f"ROV state: {state}")

    # Stop video and clean up
    VIDEO_RUNNING = False
    thread.join()

    rov.disarm()
    # Context manager handles: gimbal reset, lights off, disarm, disconnect
```

---

## 15. Troubleshooting

| Problem | Solution |
|---|---|
| `ping 192.168.2.2` fails | Check: ROV powered on? FXTI connected? Ethernet cable seated? IP set to `192.168.2.1/24`? |
| "Connection refused" or MAVLink timeout | Close QGroundControl — it holds the MAVLink port. Verify the port at `http://192.168.2.2/vehicle/endpoints`. |
| No camera frames (`get_image()` returns `None`) | Verify camera port at `http://192.168.2.2/vehicle/video-manager`. Make sure GStreamer is installed. Check that no other application is consuming the video stream. |
| GStreamer import error | Re-run the GStreamer verification command from Section 3.3, Step 4. Ensure `python3-gi` and `gir1.2-gstreamer-1.0` are installed. |
| ROV won't arm | Check battery level. QGroundControl may show arming pre-check failures. Ensure the autopilot has a GPS lock or that pre-arm checks are disabled for indoor/underwater use. |
| Gripper doesn't move | Try different `gripper_servo_n` values (1 or 2). Run `python helpers/gripper.py` to cycle through servos and identify the correct one. |
| Lights don't respond | Verify `lights_servo_n` in QGroundControl (usually 13). |
| ROV moves unexpectedly or drifts | Perform sensor calibration in QGroundControl (accelerometer, compass). Check for current underwater. |
| `move()` has no effect | Make sure the ROV is armed first (`rov.arm()`). |

---

## 16. API Quick Reference

```
BlueROV(rov_ip, rov_port, gripper_servo_n, lights_servo_n, camera_port)
├── connect()                    → Connect to autopilot via MAVLink
├── set_gripper_connect(servo_n) → Initialize gripper on servo
├── arm()                        → Enable motors
├── disarm()                     → Disable motors
├── move(x, y, z, yaw)          → Manual thruster control (-100 to 100 each)
├── look_at(tilt, roll, pan)     → Gimbal control (tilt: -45 to 45 degrees)
├── open_gripper()               → Open the gripper
├── close_gripper()              → Close the gripper
├── set_lights(intensity)        → Set light brightness (0 to 100)
├── get_image()                  → Returns (frame, success_bool)
└── get_state(type=None)         → Returns MAVLink telemetry dict
```

**Context manager** (`with rov:`) handles connect, gripper init, camera start, and cleanup automatically.
