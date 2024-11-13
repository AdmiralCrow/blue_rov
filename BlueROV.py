try:
    from .helpers import camera, gripper, utils
    print('Imported as package')
except:
    from helpers import camera, gripper, utils
    print('Imported absolutely')
#Main BlueROV class
class BlueROV:
    """BlueRov class prototype. Intended to cast the basic robot movements and store essential information"""
    
    def __init__(self,
                rov_ip='192.168.2.1',   # IP address of the BlueROV, check it at GCS Client Link port at http://192.168.2.2/vehicle/endpoints
                rov_port='14550',       # Port for communication, check the port by looking for GCS Client Link port at http://192.168.2.2/vehicle/endpoints
                gripper_servo_n = 1,    # Check the servo in the specific blueROV, sometimes it is 1 or 2
                lights_servo_n = 13,    # Lights servo number, check the number in the QGroundConrol app
                camera_port = 5600):    # Check the port by acessing the blueROV computer at http://192.168.2.2/vehicle/video-manager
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
        self.gripper_servo_n = gripper_servo_n
        

    def __enter__(self):
        self.connect()
        self.set_gripper_connect(self.gripper_servo_n)
        self.camera = camera.Video(ip_address=self.rov_ip, port=self.camera_port)
        self.look_at(0, 0, 0)

    
    def __exit__(self, exc_type, exc_value, traceback):
        self.look_at(0, 0, 0)
        self.set_lights(0)
        self.disarm()
        self.autopilot.close()

    def connect(self):
        """Connect to the autopilot."""
        self.autopilot = utils.connect_to_autopilot(self.rov_ip, self.rov_port)

    def set_gripper_connect(self, servo_n):
        """
        Connect the gripper to the autopilot.

        Args:
            servo_n (int): Servo number for the gripper.
        """
        self.gripper = gripper.Gripper(self.autopilot, servo_n)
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
        utils.move(self.autopilot, x, y, z, yaw, button)

    def look_at(self, tilt=0, roll=0, pan=0):
        """
        Command the BlueROV camera to look at specified angles.

        Args:
            tilt (int): Tilt angle.
            roll (int): Roll angle.
            pan (int): Pan angle.
        See function look_at() for details.
        """
        utils.look_at(self.autopilot, tilt, roll, pan)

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
        intensity = 4 * utils.clip(intensity, 0, 100) + 1100 # Sends a pwd command to the servo, 1100 means off 1500 means on.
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





