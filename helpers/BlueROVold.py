# helper.py

# Import mavutil
from pymavlink import mavutil
import gi
import numpy as np
gi.require_version('Gst', '1.0')
from gi.repository import Gst


def clip_and_convert(value, a=-100, b=100):
    """
    Util function
    Clips a given value between specified lower and upper bounds and converts the result into an integer.

    Args:
        value (float): The value to be clipped and converted.
        a (float, optional): The lower bound for clipping (default is -100).
        b (float, optional): The upper bound for clipping (default is -100).

    Returns:
        int: The clipped and converted integer value.
    """
    return int(max(min(value, b), a))

def connect_to_autopilot(ip, port):
    """
    Connects to the autopilot (Pixhawk) from the surface computer using MAVLink.

    Args:
        ip (str): The IP address of the autopilot.
        port (str): The port number for the MAVLink connection.

    Returns:
        pymavlink.mavutil.mavlink_connection: A MAVLink connection object representing the connection to the autopilot.
    """
    autopilot = mavutil.mavlink_connection(f'udpin:{ip}:{port}')
    autopilot.wait_heartbeat()  # Wait for a heartbeat from the autopilot
    print('Successful MAVLink connection to:', f'udpin:{ip}:{port}')
    return autopilot

def look_at(autopilot, tilt, roll=0, pan=0):
    """
    Moves gimbal to given position
    Args:
        tilt (float): tilt angle in degrees (0 is forward). Should belong to the interval [-45, 45]. Any other value will be clipped to this interval.
        roll (float, optional): pan angle in centidegrees (0 is forward): NOT WORKING
        pan  (float, optional): pan angle in centidegrees (0 is forward): NOT WORKING
    """
    tilt = 10 * clip_and_convert(tilt, -45, 45)

    autopilot.mav.command_long_send(
        autopilot.target_system,
        autopilot.target_component,
        mavutil.mavlink.MAV_CMD_DO_MOUNT_CONTROL,
        1,
        tilt,
        roll,
        pan,
        0, 0, 0,
        mavutil.mavlink.MAV_MOUNT_MODE_MAVLINK_TARGETING)

def move(autopilot, x, y, z, yaw, button=0):
        """
        Move the BlueROV connected using the autopilot connection.

        Args:
            autopilot (pymavlink.mavutil.mavlink_connection): Connection to the ROV
            x (int): X-axis control.
            y (int): Y-axis control.
            z (int): Z-axis control.
            yaw (int): Yaw control.
            x, y, z and yaw should be integers in the interval [-90, 90]. 
            Any value outside will be clipped to the interval for safety reasons.
            Values within (-15, 15) will give no thrust to the motors.
            button (int): Button control.
        """
        """Mavlink Warning
        Because of some legacy workaround, z will work between [0-1000]
        where 0 is full reverse, 500 is no output and 1000 is full throttle.
        x,y and yaw will be between [-1000 and 1000].
        """
        safety_percentage = 90
        x = 10 * clip_and_convert(x, -safety_percentage, safety_percentage)
        y = 10 * clip_and_convert(y, -safety_percentage, safety_percentage)
        z = 5 * clip_and_convert(z, -safety_percentage, safety_percentage) + 500
        yaw = 10 * clip_and_convert(yaw, -safety_percentage, safety_percentage)
        # print('sending', x,y,z,yaw)
        autopilot.mav.manual_control_send(autopilot.target_system, x, y, z, yaw, button)

#Gripper classes
class RawServoOutput:
    """ A class for commanding a mavlink-controlled servo output port. """
    # https://mavlink.io/en/messages/common.html#MAV_CMD_DO_SET_SERVO
    CMD_SET = mavutil.mavlink.MAV_CMD_DO_SET_SERVO

    def __init__(self, master, instance, pwm_limits=(1100, 1500, 1900),
                 set_default=True):
        """ Initialise a RawServoOutput instance.

        'master' is a mavlink connection
        'instance' is the servo output (e.g. Pixhawk MAIN 1-8, AUX 9-16)
        'pwm_limits' is a tuple of min, default, and max pwm pulse-widths
            in microseconds (default (1100, 1500, 1900)).
        'set_default' is a boolean specifying whether to command the output
            to the specified default pulse-width (default True).

        """
        self.master     = master
        self.instance   = instance
        self.min_us, self._current, self.max_us = pwm_limits
        self._diff      = self.max_us - self.min_us

        if set_default:
            self.set_direct(self._current)

    def set_direct(self, us):
        """ Directly set the PWM pulse width.

        'us' is the PWM pulse width in microseconds.
            Must be between self.min_us and self.max_us.

        """
        assert self.min_us <= us <= self.max_us, "Invalid input value."

        # self.master.set_servo(self.instance, us) or:
        self.master.mav.command_long_send(
            self.master.target_system, self.master.target_component,
            self.CMD_SET,
            0, # first transmission of this command
            self.instance, us,
            0,0,0,0,0 # unused parameters
        )
        self._current = us

    def set_ratio(self, proportion):
        """ Set the PWM pulse-width ratio (auto-scale between min and max).

        'proportion' is a 0-1 value, where 0 corresponds to self.min_us, and
            1 corresponds to self.max_us.

        """
        self.set_direct(proportion * self._diff + self.min_us)

    def inc(self, us=50):
        """ Increment the PWM pulse width by 'us' microseconds. """
        self.set_direct(max(self.max_us, self._current+us))

    def dec(self, us=50):
        """ Decrement the PWM pulse width by 'us' microseconds. """
        self.set_direct(min(self.min_us, self._current-us))

    def set_min(self):
        """ Set the PWM to self.min_us. """
        self.set_ratio(0)

    def set_max(self):
        """ Set the PWM to self.max_us. """
        self.set_ratio(1)

    def center(self):
        """ Set the PWM to half-way between self.min_us and self.max_us. """
        self.set_ratio(0.5)

class AuxServoOutput(RawServoOutput):
    """ A class representing a mavlink-controlled auxiliary servo output. """
    def __init__(self, master, servo_n, main_outputs=8, **kwargs):
        """ Initiliase a servo instance.

        'master' is a mavlink connection.
        'servo_n' is one of the auxiliary servo outputs, like the servo_n
            outputs with QGroundControl joystick control.
            Most likely a value between 1-3, but possibly up to 6 or 8
            depending on setup.
        'main_outputs' is the number of MAIN outputs are present on the
            autopilot device (default 8).
        **kwargs are passed to RawServoOutput.

        """
        super().__init__(master, servo_n+main_outputs, **kwargs)
        self._main_outputs = main_outputs

    @property
    def servo_n(self):
        """ Return the AUX servo number of this output. """
        return self.instance - self._main_outputs

class Gripper(AuxServoOutput):
    """ A class representing a Blue Robotics' gripper. """
    def __init__(self, master, servo_n, pwm_limits=(1100, 1400, 1600),
                 **kwargs):
        """ Initialise a Gripper instance.

        'master' is a mavlink connection.
        'servo_n' is one of the auxiliary servo outputs, like the servo_n
            outputs with QGroundControl joystick control.
            Most likely a value between 1-3, but possibly up to 6 or 8
            depending on setup.
        'pwm_limits' is a tuple of min, default, and max pwm pulse-widths
            in microseconds (default (1100, 1100, 1900)).
        **kwargs are passed to AuxServoOutput.

        """
        super().__init__(master, servo_n, pwm_limits=pwm_limits, **kwargs)

    def open(self):
        """ Command the gripper to open. """
        self.set_max()

    def close(self):
        """ Command the gripper to close. """
        self.set_min()

#Classes for the camera
class Video:
    def __init__(self, port=5600):
        """Initializes the Video class with the given UDP port."""
        Gst.init(None)
        self.port = port
        self.latest_frame = self._new_frame = None
        self.video_source = 'udpsrc port={}'.format(self.port)
        self.video_codec = '! application/x-rtp, payload=96 ! rtph264depay ! h264parse ! avdec_h264'
        self.video_decode = '! decodebin ! videoconvert ! video/x-raw,format=(string)BGR ! videoconvert'
        self.video_sink_conf = '! appsink emit-signals=true sync=false max-buffers=2 drop=true'
        self.video_pipe = None
        self.video_sink = None
        self.run()

    def start_gst(self, config=None):
        """Starts the GStreamer pipeline and sink."""
        if not config:
            config = [
                self.video_source,
                self.video_codec,
                self.video_decode,
                self.video_sink_conf
            ]
        command = ' '.join(config)
        self.video_pipe = Gst.parse_launch(command)
        self.video_pipe.set_state(Gst.State.PLAYING)
        self.video_sink = self.video_pipe.get_by_name('appsink0')

    def gst_to_opencv(self, sample):
        """Transforms byte array into numpy array."""
        buf = sample.get_buffer()
        caps_structure = sample.get_caps().get_structure(0)
        array = np.ndarray(
            (
                caps_structure.get_value('height'),
                caps_structure.get_value('width'),
                3
            ),
            buffer=buf.extract_dup(0, buf.get_size()), dtype=np.uint8).copy() ##FIX to make it mutable
        return array

    def frame(self):
        """Returns the latest retrieved video frame."""
        if self.frame_available:
            self.latest_frame = self._new_frame
            self._new_frame = None
        return self.latest_frame

    def frame_available(self):
        """Checks if a new frame is available."""
        return self._new_frame is not None

    def run(self):
        """Gets frame to update _new_frame."""
        self.start_gst([
            self.video_source,
            self.video_codec,
            self.video_decode,
            self.video_sink_conf
        ])
        self.video_sink.connect('new-sample', self.callback)

    def callback(self, sink):
        """Callback function to retrieve video frame."""
        sample = sink.emit('pull-sample')
        self._new_frame = self.gst_to_opencv(sample)
        return Gst.FlowReturn.OK

#Main BlueROV class
class BlueROV:
    """BlueRov class prototype. Intended to cast the basic robot movements and store essential information"""
    
    def __init__(self,
    rov_ip='192.168.2.1',
    rov_port='14550',
    gripper_servo_n=2, #Check the servo in the specific blueROV, sometimes it is 1 or 2
    lights_servo_n = 13,
    camera_port = 5600):
        """
        Initialize BlueROV instance.

        Args:
            rov_ip (str): IP address of the BlueROV.
            rov_port (str): Port number for communication.
            gripper_servo_n (int): Servo number for gripper.
        """
        self.autopilot = None
        self.gripper = None
        self.rov_ip = rov_ip
        self.rov_port = rov_port
        self.camera_port = camera_port
        self.lights_servo_n = lights_servo_n
        self.connect()
        self.set_gripper_connect(gripper_servo_n)
        self.camera = Video(port = self.camera_port)

    def connect(self):
        """Connect to the autopilot."""
        self.autopilot = connect_to_autopilot(self.rov_ip, self.rov_port)

    def set_gripper_connect(self, servo_n):
        """
        Connect the gripper to the autopilot.

        Args:
            servo_n (int): Servo number for the gripper.
        """
        self.gripper = Gripper(self.autopilot, servo_n)
        print(f'Gripper connected with servo number {servo_n}')

    def arm(self):
        """Arm the BlueROV."""
        self.autopilot.arducopter_arm()
        self.autopilot.motors_armed_wait()
        print('ROV armed!')

    def disarm(self):
        """Disarm the BlueROV."""
        self.autopilot.arducopter_disarm()
        self.autopilot.motors_disarmed_wait()
        print('ROV disarmed!')

    def move(self, x, y, z, yaw, button=0):
        """
        Move the BlueROV.

        Args:
            x (int): X-axis control.
            y (int): Y-axis control.
            z (int): Z-axis control.
            yaw (int): Yaw control.
            button (int): Button control.
        See function move() for details.
        """
        move(self.autopilot, x, y, z, yaw, button)

    def look_at(self, tilt=0, roll=0, pan=0):
        """
        Command the BlueROV camera to look at specified angles.

        Args:
            tilt (int): Tilt angle.
            roll (int): Roll angle.
            pan (int): Pan angle.
        See function look_at() for details.
        """
        look_at(self.autopilot, tilt, roll, pan)

    def open_gripper(self):
        """
        Opens the gripper.

        This method triggers the gripper to open.
        """
        self.gripper.open()

    def close_gripper(self):
        """
        Closes the gripper.

        This method triggers the gripper to close.
        """
        self.gripper.close()

    def set_lights(self, intensity):
        """
        Controls the intensity of the ROV lights.

        Parameters:
            intensity (int): The intensity of the lights, ranging from 0 to 100. 
        """
        intensity = 4 * clip_and_convert(intensity, 0, 100) + 1100 # Sends a pwd command to the servo, 1100 means off 1500 means on.
        self.autopilot.set_servo(self.lights_servo_n, intensity)


    def get_image(self):
        """Receives current image from the BlueROV. 
        Returns:
            frame (numpy.ndarray): BGR image as a numpy array. None if there is no any images.
            ret (boolean): True if the image was acquired succesfuly, False otherwise.
            """
        frame = self.camera.frame()
        ret = type(frame) != type(None)
        return frame, ret

    def get_state(self, type = None):
        """Receive state information from the BlueROV. 
        
        Args:
            type (str): Mavlink message type, refer to test_files/state_message.py for examples.
        Returns:
            message (dict): Dictionary with values."""
        return self.autopilot.recv_match(type = type).to_dict()