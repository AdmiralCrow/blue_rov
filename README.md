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



# Usage
[Back to top](#table-of-contents)

<!-- Usage section content goes here -->

# Features
[Back to top](#table-of-contents)

<!-- Features section content goes here -->
