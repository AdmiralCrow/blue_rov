# BlueroboticsROV
This repo is intended to expose the basic capabilities of a BlueROV robot. This contains the BlueROV class implementation that manages the connection to the robot and exposes its basic commands. 
Further, object recognition tasks can be performed and are implemented using YOLO architectures.

# Table of Contents

- [Installation and Set-up](#Installation-and-Set-up)
- [Usage](#usage)
- [Features](#features)

# Installation and Set-up
[Back to top](#table-of-contents)
This installation process was built for a Ubuntu-based companion machine.

## Python packages

Clone this repo into your local machine.

Install the python requirements `requirements.txt` as
```bash
pip3 install -r requirements.txt
```

The BlueROV's camera streams its data utilizing GStreamer. To install it execute
```bash
sudo apt-get install gstreamer-1.0
sudo apt-get install gstreamer1.0-dev
```
To use GStreamer in Python we need to install python-bindings
```bash
sudo apt-get install python3-gi python-gst-1.0 
sudo apt-get install libgirepository1.0-dev
sudo apt-get install libcairo2-dev gir1.2-gstreamer-1.0
```
The main connection between Python and GStreamer is given by pycairo and PyGObject, which need to be installed
```bash
pip install pycairo
pip install PyGObject
```
Check if the essentials were installed correctly by executing
```bash
python3 -c "import gi; gi.require_version('Gst', '1.0'); \
gi.require_version('GstApp', '1.0'); \
gi.require_version('GstVideo', '1.0'); \
gi.require_version('GstBase', '1.0')"
```
## Ip configuration
Before starting, make sure the BlueROV is on and connect the FXTI (little blue box) to the companion computer.
When plugged change the ip address to `192.168.2.1` with net mask `255.255.255.0` by following the instructions [here](https://bluerobotics.com/learn/bluerov2-software-setup/#installing-qgroundcontrol).

## QGroundControl
Download the BlueRobotics recommended version from [here](https://s3.amazonaws.com/downloads.bluerobotics.com/QGC/latest/QGroundControl.AppImage).

**Before opening QGroundControl the first time** run 
```bash
sudo usermod -a -G dialout $USER
sudo apt-get remove modemmanager -y
sudo apt install gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl -y
sudo apt install libfuse2 -y
sudo apt install libxcb-xinerama0 libxkbcommon-x11-0 libxcb-cursor0 -y
```
To open QGroundControl, navigate to the folder where the file QGroundControl.AppImage is. Enable it to execute as a program or run
```bash
chmod +x ./QGroundControl.AppImage
```
It can be run by double clicking the incon or executing
```bash
./QGroundControl.AppImage
```

# BlueROV Class API Documentation

The `BlueROV` class is a Python class designed to control and interact with a BlueROV (Blue Robotics’ Remote Operated Vehicle) using MAVLink protocol. It handles basic movements, gripper control, camera interaction, and light control.

## Class: `blue_rov.BlueROV`

This class represents the BlueROV, enabling communication with the vehicle's autopilot and controlling key hardware components such as the gripper, lights, and camera.

#### `blue_rov.BlueROV(rov_ip='192.168.2.1', rov_port='14550', gripper_servo_n=1, lights_servo_n=13, camera_port=5600)`
- **Description**: Initializes the `BlueROV` instance with essential connection parameters, such as the ROV's IP, port, gripper servo number, lights servo number, and camera port.
- **Arguments**:
  - `rov_ip` (`str`): The IP address of the BlueROV.
  - `rov_port` (`str`): The communication port for the BlueROV.
  - `gripper_servo_n` (`int`): The servo number for the gripper.
  - `lights_servo_n` (`int`): The servo number for the lights.
  - `camera_port` (`int`): The UDP port for receiving camera feed.

### Attributes:

- **`autopilot`** (`None` or `pymavlink.mavutil.mavlink_connection`): A connection to the autopilot (Pixhawk) that controls the BlueROV.
- **`gripper`** (`Gripper` or `None`): The gripper object, which is used to control the gripper servo.
- **`rov_ip`** (`str`): The IP address of the BlueROV (default: `'192.168.2.1'`).
- **`rov_port`** (`str`): The port number for communication with the BlueROV (default: `'14550'`).
- **`camera_port`** (`int`): The UDP port for the camera feed (default: `5600`).
- **`lights_servo_n`** (`int`): The servo number for controlling the lights (default: `13`).
- **`gripper_servo_n`** (`int`): The servo number for controlling the gripper (default: `1`).

### Methods:


#### `connect()`
- **Description**: Establishes a connection to the BlueROV's autopilot using MAVLink.
- **Usage**: Typically called when setting up the `BlueROV`.
- **Returns**: `None`

#### `set_gripper_connect(servo_n)`
- **Description**: Connects the gripper to the autopilot via the specified servo number.
- **Arguments**:
  - `servo_n` (`int`): The servo number for the gripper.
- **Returns**: `None`

#### `arm()`
- **Description**: Arms the BlueROV, making it ready for movement.
- **Usage**: Used before sending movement commands to the ROV.
- **Returns**: `None`

#### `disarm()`
- **Description**: Disarms the BlueROV, stopping all movements and making it safe for handling.
- **Usage**: Used after completing operations to stop the vehicle.
- **Returns**: `None`

#### `move(x, y, z, yaw, button=0)`
- **Description**: Moves the BlueROV based on the given control parameters.
- **Arguments**:
  - `x` (`int`): X-axis control (clip between -100 to 100).
  - `y` (`int`): Y-axis control (clip between -100 to 100).
  - `z` (`int`): Z-axis control (clip between -100 to 100).
  - `yaw` (`int`): Yaw control (clip between -100 to 100).
  - `button` (`int`): Button control (optional).
- **Returns**: `None`

#### `look_at(tilt=0, roll=0, pan=0)`
- **Description**: Commands the BlueROV camera to adjust its orientation to specific tilt, roll, and pan angles.
- **Arguments**:
  - `tilt` (`int`): Tilt angle in degrees (0 is forward, range: -45 to 45).
  - `roll` (`int`): Roll angle (currently not working).
  - `pan` (`int`): Pan angle (currently not working).
- **Returns**: `None`

#### `open_gripper()`
- **Description**: Opens the gripper by sending the appropriate control signal to the connected servo.
- **Returns**: `None`

#### `close_gripper()`
- **Description**: Closes the gripper by sending the appropriate control signal to the connected servo.
- **Returns**: `None`

#### `set_lights(intensity)`
- **Description**: Controls the intensity of the BlueROV's lights. Sends a PWM signal to the lights' servo.
- **Arguments**:
  - `intensity` (`int`): The desired intensity of the lights (range: 0 to 100). 
- **Returns**: `None`

#### `get_image()`
- **Description**: Retrieves the current image frame from the BlueROV's camera.
- **Returns**:
  - `frame` (`numpy.ndarray` or `None`): The current camera frame as a NumPy array in BGR format. `None` if no image is available.
  - `ret` (`bool`): `True` if the image was successfully retrieved, `False` otherwise.

#### `get_state(type=None)`
- **Description**: Retrieves state information from the BlueROV via MAVLink.
- **Arguments**:
  - `type` (`str`): The MAVLink message type (optional). For details on types, refer to the [`state_message.py`](https://github.com/FIU-MoRA-Lab/BlueroboticsROV/blob/main/test_files/state_message.py) for examples.
- **Returns**:
  - `message` (`dict`): A dictionary with the state information returned by the MAVLink message.

---

## Example Usage:
Assuming you clonned this repository in the folder `blue_rov`. Run the example 
```bash
python blue_rov/rov_test.py
```

# Usage
[Back to top](#table-of-contents)

<!-- Usage section content goes here -->

# Features
[Back to top](#table-of-contents)

<!-- Features section content goes here -->
