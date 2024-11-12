"""
BlueROV Tutorial

This script demonstrates the usage of the BlueROV class to control a BlueROV robot. 
It shows how to interact with the robot's camera, control the thrusters, arm and disarm the ROV, and manipulate the gripper and lights.
It also includes a parallel thread to handle live video streaming from the ROV's camera.
"""

# Import necessary libraries
from helpers.BlueROV import BlueROV     # Import the BlueROV class from the helper_rov module
import time                             # Import the time module for time-related functions
import cv2                              # Import OpenCV library for image processing
import threading                        # Import threading to handle parallel video streaming

# Constants
VIDEO_THREAD = True  # Global flag to control video streaming thread
WAITING_TIME = 0.02  # Time to wait between frames in seconds

def broadcast_video(rov):
    """
    This function runs in a separate thread to continuously retrieve and display video frames from the BlueROV.
    It uses OpenCV's imshow to display the live video stream.
    """
    global VIDEO_THREAD
    video_title = 'Online Video'  # Window title for the live video feed

    # Continuous video capture loop until the global flag VIDEO_THREAD is set to False
    while VIDEO_THREAD:
        frame, ret = rov.get_image()  # Retrieve a frame from the ROV

        # Wait for a valid frame if the initial frame retrieval fails
        while not ret and VIDEO_THREAD:
            frame, ret = rov.get_image()
        
        # Display the frame
        cv2.imshow(video_title, frame)
        cv2.waitKey(int(WAITING_TIME * 1000))  # Wait for the specified time before fetching the next frame

    # Cleanup: Close the video window when the loop ends
    cv2.destroyWindow(video_title)
    print('Video thread finished\nReceiving image')

    # Fetch the last frame once the video thread is done
    frame, ret = rov.get_image()
    while not ret:
        frame, ret = rov.get_image()
        time.sleep(WAITING_TIME)  # Wait for a valid frame

    # Display the last frame with its shape (dimensions)
    cv2.imshow(f'Received frame with dimensions {frame.shape}', frame)
    print("Press any key to exit")
    cv2.waitKey(0)
    cv2.destroyAllWindows()

if __name__ == '__main__':
    """
    Main entry point to control the BlueROV. This block of code runs the ROV's operations and starts the video stream.
    It performs various actions like controlling lights, moving the ROV, and interacting with the gripper.
    """
    print('Close QGroundControl app if opened!')

    # Initialize BlueROV instance with specific parameters
    rov = BlueROV(rov_ip='192.168.2.1',  # IP address of the BlueROV, check it at GCS Client Link port at http://192.168.2.2/vehicle/endpoints
                  rov_port='14550',      # Port for communication, check the port by looking for GCS Client Link port at http://192.168.2.2/vehicle/endpoints
                  gripper_servo_n=2,     # Servo number for gripper control, check the servo in the specific BlueROV, sometimes it is 1 or 2
                  lights_servo_n=13,     # Lights servo number, check the number in the QGroundControl app
                  camera_port=4777)      # Camera port. Check it by accessing the BlueROV computer at http://192.168.2.2/vehicle/video-manager

    max_speed = 50  # Maximum thrust power in percentage for movement commands
    n_commands = 5  # Number of times to execute movement commands

    # Use the context manager to ensure ROV is properly controlled
    with rov:
        # Start the video stream in a separate thread
        video_thread = threading.Thread(target=broadcast_video, args=(rov,))
        video_thread.daemon = True  # Daemon thread will exit when the main program exits
        video_thread.start()

        # Control Lights
        print('Turning on the lights')
        rov.set_lights(100)
        time.sleep(2)

        print('Turning off the lights')
        rov.set_lights(0)
        time.sleep(2)

        rov.set_lights(100)  # Turn the lights back on

        # Arm the BlueROV
        print('Arming!')
        rov.arm()

        # Look above (Minimum camera angle: -45 degrees, Maximum camera angle: 45 degrees)
        print('Looking above!')
        for angle in range(0, 50, 5):  # Increment the angle to look upward
            rov.look_at(angle, 0, 0)  # Look at the maximum camera angle
            time.sleep(0.5)

        # Look down (Minimum camera angle: -45 degrees, Maximum camera angle: 45 degrees)
        print('Looking down!')
        for angle in range(0, -50, -5):  # Increment the angle to look downward
            rov.look_at(angle, 0, 0)
            time.sleep(0.5)

        # Gripper Actions
        print('Opening the gripper!')
        rov.open_gripper()
        time.sleep(1)

        print('Closing the gripper!')
        rov.close_gripper()
        time.sleep(1)

        # Move the ROV
        print('Going forward!')
        rov.move(max_speed, 0, 0, 0)  # Move forward with maximum thrust
        time.sleep(1.0)

        print('Going right!')
        rov.move(0, max_speed, 0, 0)  # Move right with maximum thrust
        time.sleep(1)

        print('Going up!')
        rov.move(0, 0, max_speed, 0)  # Move up with maximum thrust
        time.sleep(1)

        # Turning (clockwise and counterclockwise)
        print('Turning clockwise!')
        for _ in range(n_commands):
            rov.move(0, 0, 0, max_speed)  # Turn clockwise with maximum thrust
            time.sleep(0.5)

        print('Turning counterclockwise!')
        for _ in range(n_commands):
            rov.move(0, 0, 0, -max_speed)  # Turn counterclockwise with maximum thrust
            time.sleep(0.5)

        # Vertical movement (Up and Down)
        print('Going down!')
        for _ in range(n_commands):
            rov.move(0, 0, -max_speed, 0)  # Move down with maximum thrust
            time.sleep(0.5)

        print('Going up!')
        for _ in range(n_commands):
            rov.move(0, 0, max_speed, 0)  # Move up with maximum thrust
            time.sleep(0.5)

        # Horizontal movement (Left and Right)
        print('Going right!')
        for _ in range(n_commands):
            rov.move(0, max_speed, 0, 0)  # Move right with maximum thrust
            time.sleep(0.5)

        print('Going left!')
        for _ in range(n_commands):
            rov.move(0, -max_speed, 0, 0)  # Move left with maximum thrust
            time.sleep(0.5)

        # Receive and print ROV state
        print('Receiving state')
        print(rov.get_state())

        # Stop video streaming thread
        VIDEO_THREAD = False
        video_thread.join()

        # Receive final image from the camera after stopping the video stream
        print('Disarming!')
        rov.disarm()  # The ROV is disarmed when exiting the 'with' block
