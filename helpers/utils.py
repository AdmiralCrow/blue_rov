import numpy as np
from pymavlink import mavutil

def clip(value, a=-100, b=100):
    """
    Clips a given value between specified lower and upper bounds and converts the result into an integer.

    This function ensures that the value is constrained within the specified bounds. 
    If the value is less than `a`, it will return `a`. If the value is greater than `b`, 
    it will return `b`. Otherwise, it will return the original value.

    Args:
        value (float): The value to be clipped and converted.
        a (float, optional): The lower bound for clipping. Default is -100.
        b (float, optional): The upper bound for clipping. Default is 100.

    Returns:
        int: The clipped value as an integer.

    Example:
        >>> clip(150, -100, 100)
        100
        >>> clip(-200, -100, 100)
        -100
        >>> clip(50, -100, 100)
        50
    """
    return int(max(min(value, b), a))

def connect_to_autopilot(ip, port):
    """
    Connects to the autopilot (Pixhawk) via MAVLink over UDP.

    This function sets up a MAVLink connection with the autopilot system 
    using the given IP address and port. It waits for a heartbeat from the autopilot 
    to ensure the connection is successful before returning the MAVLink connection object.

    Args:
        ip (str): The IP address of the autopilot system (e.g., '192.168.2.1').
        port (str): The port number for the MAVLink connection (e.g., '14550').

    Returns:
        pymavlink.mavutil.mavlink_connection: A MAVLink connection object representing the connection to the autopilot.

    Example:
        >>> autopilot = connect_to_autopilot('192.168.2.1', '14550')
    """
    autopilot = mavutil.mavlink_connection(f'udpin:0.0.0.0:{port}')
    autopilot.wait_heartbeat()  # Wait for a heartbeat to confirm the connection
    print(f'Successful MAVLink connection to: {ip}:{port}')
    return autopilot

def look_at(autopilot, tilt, roll=0, pan=0):
    """
    Moves the gimbal to a given position specified by tilt, roll, and pan.

    This function sends a MAVLink command to adjust the gimbal's position. 
    The tilt value is clipped to the range [-45, 45] degrees and then converted into centidegrees 
    (1 degree = 100 centidegrees). Roll and pan values are currently not implemented.

    Args:
        autopilot (pymavlink.mavutil.mavlink_connection): The connection to the autopilot.
        tilt (float): The tilt angle in degrees (0 is forward). The value will be clipped to the range [-45, 45] degrees.
        roll (float, optional): The roll angle in centidegrees (default is 0). Roll is not implemented.
        pan (float, optional): The pan angle in centidegrees (default is 0). Pan is not implemented.
    
    Example:
        >>> look_at(autopilot, 30)  # Tilt the gimbal to 30 degrees
    """
    # Clip the tilt value to the range [-45, 45] and convert to centidegrees
    tilt = 100 * clip(tilt, -45, 45)

    # Send the MAVLink command to control the gimbal mount
    autopilot.mav.command_long_send(
        autopilot.target_system,
        autopilot.target_component,
        mavutil.mavlink.MAV_CMD_DO_MOUNT_CONTROL,
        1,  # First transmission
        tilt,  # Tilt in centidegrees
        roll,  # Roll in centidegrees (not currently used)
        pan,  # Pan in centidegrees (not currently used)
        0, 0, 0,  # Unused parameters
        mavutil.mavlink.MAV_MOUNT_MODE_MAVLINK_TARGETING  # Gimbal mode
    )

def move(autopilot, x, y, z, yaw, button=0):
    """
    Sends a MAVLink command to control the BlueROV movement based on x, y, z, and yaw input.

    This function allows you to control the ROV's movement by sending manual control commands 
    through MAVLink. The x, y, z, and yaw values are clipped to the range [-90, 90] for safety, 
    and the z value is scaled differently due to a legacy workaround.

    Args:
        autopilot (pymavlink.mavutil.mavlink_connection): Connection to the ROV autopilot system.
        x (int): X-axis control value (-1000 to 1000). Values near 0 represent no movement.
        y (int): Y-axis control value (-1000 to 1000). Values near 0 represent no movement.
        z (int): Z-axis control value (0 to 1000). 0 represents full reverse, 500 represents no movement, 
                 and 1000 represents full throttle.
        yaw (int): Yaw control value (-1000 to 1000). Values near 0 represent no rotation.
        button (int, optional): Button control value. Default is 0 (no button press).

    Example:
        >>> move(autopilot, 50, 50, 500, 0)  # Move forward and upward with no yaw rotation
    """
    # Safety limit for percentage scaling (avoiding full thrust)
    safety_percentage = 90

    # Clip and scale each axis control to ensure it stays within bounds
    x = 10 * clip(x, -safety_percentage, safety_percentage)
    y = 10 * clip(y, -safety_percentage, safety_percentage)
    z = 5 * clip(z, -safety_percentage, safety_percentage) + 500  # Z scaled differently (0-1000)
    yaw = 10 * clip(yaw, -safety_percentage, safety_percentage)

    # Send the manual control command via MAVLink
    autopilot.mav.manual_control_send(autopilot.target_system, x, y, z, yaw, button)

# Example usage:
if __name__ == '__main__':
    # Connect to the autopilot (Pixhawk) at the given IP and port
    autopilot = connect_to_autopilot('192.168.2.1', '14550')
    import time
    for servo in range(18):
        autopilot.set_servo(servo, 1500)
        time.sleep(1)
    # Move the ROV forward with a slight tilt
    move(autopilot, 50, 0, 500, 0)  # Move forward along X-axis, no Y, neutral Z, no yaw

    # Move the gimbal to 30 degrees tilt
    look_at(autopilot, 30)  # Tilt the gimbal forward to 30 degrees
