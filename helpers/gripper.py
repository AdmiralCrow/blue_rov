"""
MAVLink Gripper Control

This script demonstrates how to control a servo output (specifically a gripper) 
via MAVLink commands sent to a Pixhawk autopilot. The script provides classes for 
direct PWM control of servo outputs and implements a specialized gripper control class.
The connection to the autopilot is made over a UDP link, and the gripper can be 
commanded to open and close using PWM signals.

Requires: pymavlink
"""

from pymavlink import mavutil
import time

# Base class for commanding a MAVLink-controlled servo output
class RawServoOutput:
    """ A class for commanding a MAVLink-controlled servo output port. """
    
    # MAVLink command to set the servo position
    CMD_SET = mavutil.mavlink.MAV_CMD_DO_SET_SERVO

    def __init__(self, master, instance, pwm_limits=(1100, 1500, 1900), set_default=True):
        """
        Initialize a RawServoOutput instance for controlling a servo.

        Args:
            master (mavutil.mavlink_connection): A MAVLink connection instance.
            instance (int): The servo output instance (e.g., Pixhawk MAIN 1-8, AUX 9-16).
            pwm_limits (tuple, optional): Tuple of (min, default, max) PWM values in microseconds.
                                          Defaults to (1100, 1500, 1900).
            set_default (bool, optional): If True, sets the servo to the default PWM value.
                                          Defaults to True.
        """
        self.master = master  # The MAVLink master connection
        self.instance = instance  # The servo output instance (MAIN or AUX port)
        self.min_us, self._current, self.max_us = pwm_limits  # PWM pulse width limits (in microseconds)
        self._diff = self.max_us - self.min_us  # Difference between max and min pulse width

        if set_default:
            self.set_direct(self._current)  # Set the servo to the default PWM value if set_default is True

    def set_direct(self, us):
        """
        Directly set the PWM pulse width for the servo.

        Args:
            us (int): The PWM pulse width in microseconds. Must be between self.min_us and self.max_us.
        """
        assert self.min_us <= us <= self.max_us, "Invalid PWM value."
        
        # Send the MAVLink command to set the PWM value
        self.master.mav.command_long_send(
            self.master.target_system, self.master.target_component,
            self.CMD_SET, 0,  # First transmission of the command
            self.instance, us,  # Servo instance and the desired pulse width
            0, 0, 0, 0, 0  # Unused parameters
        )
        self._current = us  # Update the current PWM value

    def set_ratio(self, proportion):
        """
        Set the PWM pulse-width ratio.

        Args:
            proportion (float): A value between 0 and 1, where 0 corresponds to min_us and 1 corresponds to max_us.
        """
        self.set_direct(proportion * self._diff + self.min_us)

    def inc(self, us=50):
        """
        Increment the PWM pulse width by a specified value.

        Args:
            us (int, optional): The amount to increment the PWM in microseconds. Defaults to 50.
        """
        self.set_direct(min(self.max_us, self._current + us))  # Ensure the value doesn't exceed the maximum

    def dec(self, us=50):
        """
        Decrement the PWM pulse width by a specified value.

        Args:
            us (int, optional): The amount to decrement the PWM in microseconds. Defaults to 50.
        """
        self.set_direct(max(self.min_us, self._current - us))  # Ensure the value doesn't fall below the minimum

    def set_min(self):
        """ Set the servo to the minimum PWM value (min_us). """
        self.set_ratio(0)

    def set_max(self):
        """ Set the servo to the maximum PWM value (max_us). """
        self.set_ratio(1)

    def center(self):
        """ Set the servo to the halfway point between min_us and max_us. """
        self.set_ratio(0.5)

# Class for commanding an auxiliary servo output
class AuxServoOutput(RawServoOutput):
    """ A class for commanding a MAVLink-controlled auxiliary servo output. """
    
    def __init__(self, master, servo_n, main_outputs=8, **kwargs):
        """
        Initialize an auxiliary servo instance.

        Args:
            master (mavutil.mavlink_connection): A MAVLink connection instance.
            servo_n (int): The auxiliary servo number (1 to 8, depending on the setup).
            main_outputs (int, optional): The number of main servo outputs available. Defaults to 8.
            **kwargs: Additional arguments passed to the RawServoOutput constructor.
        """
        # Superclass initialization with auxiliary servo instance number
        super().__init__(master, servo_n + main_outputs, **kwargs)
        self._main_outputs = main_outputs  # Number of main servo outputs (usually 8)

    @property
    def servo_n(self):
        """ Return the auxiliary servo number of this output. """
        return self.instance - self._main_outputs

# Class for controlling the Blue Robotics gripper (based on AuxServoOutput)
class Gripper(AuxServoOutput):
    """ A class representing a Blue Robotics' gripper. """
    
    def __init__(self, master, servo_n, pwm_limits=(1100, 1400, 1600), **kwargs):
        """
        Initialize a Gripper instance.

        Args:
            master (mavutil.mavlink_connection): A MAVLink connection instance.
            servo_n (int): The auxiliary servo number for the gripper control.
            pwm_limits (tuple, optional): Tuple of (min, default, max) PWM pulse-widths in microseconds.
                                          Defaults to (1100, 1400, 1600).
            **kwargs: Additional arguments passed to the AuxServoOutput constructor.
        """
        # Initialize the gripper as an auxiliary servo output
        super().__init__(master, servo_n, pwm_limits=pwm_limits, **kwargs)

    def open(self):
        """ Command the gripper to open (set to max PWM). """
        self.set_max()

    def close(self):
        """ Command the gripper to close (set to min PWM). """
        self.set_min()

# Main block to test the gripper control
if __name__ == '__main__':
    # Connect to the Pixhawk autopilot via UDP
    autopilot = mavutil.mavlink_connection('udpin:192.168.2.1:14550')
    
    # Wait for a heartbeat to confirm the connection is established
    autopilot.wait_heartbeat()

    print('Checking gripper servo port from 0 to 19')
    
    # Try controlling the gripper on servo outputs 0 to 19
    for servo in range(0, 20):  # Create a Gripper instance on servo_2 (AUX output 2)
        print(f'Trying servo ID {servo}')
        
        # Create the Gripper object (assuming servo_n is mapped correctly)
        gripper = Gripper(autopilot, servo)

        # Open and close the gripper a few times for testing
        for _ in range(2):
            gripper.open()
            print('Command: Open gripper')
            time.sleep(1)
            gripper.close()
            print('Command: Close gripper')
            time.sleep(1)
