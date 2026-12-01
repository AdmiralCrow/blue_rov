"""
Quick BlueROV maneuver:
- Go DOWN for 4 seconds
- Do a slow 360° yaw
- Go UP for 6 seconds
"""

import time
from BlueROV import BlueROV

# ---- Tunables ----
HEAVE_SPEED = 40        # % thrust for vertical motion
DOWN_TIME = 4.0         # seconds down
UP_TIME = 6.0           # seconds up

YAW_SPEED = 20          # % thrust for yaw (slow)
YAW_TIME = 18.0         # seconds to approximate ~360° at YAW_SPEED
# Tip: If you don't complete a full 360, increase YAW_TIME or YAW_SPEED slightly.

def hold_move(rov, x=0, y=0, z=0, yaw=0, duration=0.0):
    """Send a move command, hold it for 'duration', then stop."""
    rov.move(x, y, z, yaw)
    time.sleep(duration)
    rov.move(0, 0, 0, 0)  # neutral/stop

if __name__ == "__main__":
    print("Close QGroundControl if it's open!")

    # Create the ROV object (adjust ports as needed)
    rov = BlueROV(
        rov_ip="192.168.2.1",
        rov_port="14550",
        gripper_servo_n=2,
        lights_servo_n=13,
        camera_port=4777
    )

    try:
        with rov:
            # Optional: lights for visibility
            rov.set_lights(100)
            time.sleep(0.5)

            # Arm and settle briefly
            print("Arming...")
            rov.arm()
            time.sleep(1.0)

            # 1) Go DOWN for 4 seconds (negative Z is down per your tutorial)
            print("Going down...")
            hold_move(rov, z=-HEAVE_SPEED, duration=DOWN_TIME)

            # 2) Slow 360 yaw (clockwise). Use negative yaw for CCW if preferred.
            print("Yawing clockwise ~360°...")
            hold_move(rov, yaw=YAW_SPEED, duration=YAW_TIME)

            # 3) Go UP for 6 seconds (positive Z is up)
            print("Going up...")
            hold_move(rov, z=HEAVE_SPEED, duration=UP_TIME)

            # Stop and disarm
            print("Stopping and disarming...")
            rov.move(0, 0, 0, 0)
            time.sleep(0.5)
            rov.disarm()

            # Lights off
            rov.set_lights(0)
            print("Done.")

    except KeyboardInterrupt:
        # Emergency stop on Ctrl+C
        try:
            rov.move(0, 0, 0, 0)
            rov.set_lights(0)
            rov.disarm()
        except Exception:
            pass
        print("\nInterrupted, ROV disarmed.")
