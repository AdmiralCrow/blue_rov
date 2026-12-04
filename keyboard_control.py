"""
BlueROV Keyboard Controller

WASD-style controls:
    W = Forward        S = Backward
    A = Strafe Left    D = Strafe Right
    Space = Ascend     C = Descend
    Q = Rotate Left    E = Rotate Right

    L = Toggle lights on/off
    P = Toggle arm/disarm
    R = Single sonar ping (forward)
    T = Toggle continuous sonar scanning
    ESC = Stop and exit
"""

import os
import sys

if sys.platform == 'darwin' and 'DYLD_LIBRARY_PATH' not in os.environ:
    homebrew_lib = '/opt/homebrew/lib'
    if os.path.isdir(homebrew_lib):
        os.environ['DYLD_LIBRARY_PATH'] = homebrew_lib
        os.execv(sys.executable, [sys.executable] + sys.argv)

from BlueROV import BlueROV
from pynput import keyboard
from brping import Ping360
import threading
import time
import signal
import atexit
import cv2
import numpy as np
from datetime import datetime

THRUST = 25
HEARTBEAT_TIMEOUT = 5
SONAR_SAMPLES = 1200
SONAR_RANGE_M = 20
SONAR_ANGLE_STEP = 2
SONAR_SAMPLE_PERIOD = int(2 * SONAR_RANGE_M / (SONAR_SAMPLES * 25e-9 * 1500))
PING_DISPLAY_SECONDS = 3

SONAR_IP = '192.168.2.2'
SONAR_PORT = 9092

keys_pressed = set()
running = True
lights_on = False
armed = False
sonar = None
sonar_scanning = False
_rov_ref = None

sonar_display = None
sonar_display_lock = threading.Lock()
sonar_device_lock = threading.Lock()

def emergency_stop():
    global running
    running = False
    if _rov_ref is None:
        return
    try:
        _rov_ref.move(0, 0, 0, 0)
        _rov_ref.set_lights(0)
        _rov_ref.disarm()
    except:
        pass
    print("\n*** EMERGENCY STOP — DISARMED ***")

def _signal_handler(sig, frame):
    emergency_stop()
    sys.exit(0)

def on_press(key):
    try:
        keys_pressed.add(key.char)
    except AttributeError:
        keys_pressed.add(key)

def on_release(key):
    global running
    if key == keyboard.Key.esc:
        running = False
        return False
    try:
        keys_pressed.discard(key.char)
    except AttributeError:
        keys_pressed.discard(key)

def get_movement():
    x = y = z = yaw = 0

    if 'w' in keys_pressed:
        x += THRUST
    if 's' in keys_pressed:
        x -= THRUST
    if 'a' in keys_pressed:
        y -= THRUST
    if 'd' in keys_pressed:
        y += THRUST
    if keyboard.Key.space in keys_pressed:
        z += THRUST
    if 'c' in keys_pressed:
        z -= THRUST
    if 'q' in keys_pressed:
        yaw -= THRUST
    if 'e' in keys_pressed:
        yaw += THRUST

    return x, y, z, yaw

def render_ping(data):
    h, w = 120, len(data)
    img = np.zeros((h, w), dtype=np.uint8)
    for x in range(w):
        bar_h = int(data[x] * h / 255)
        if bar_h > 0:
            img[h - bar_h:, x] = data[x]
    return cv2.applyColorMap(img, cv2.COLORMAP_JET)

def sonar_loop(sonar_dev):
    global running, sonar_scanning, sonar_display
    scan_data = np.zeros((400, SONAR_SAMPLES), dtype=np.uint8)

    while running:
        if not sonar_scanning:
            time.sleep(0.1)
            continue

        for angle in range(0, 400, SONAR_ANGLE_STEP):
            if not running or not sonar_scanning:
                break
            with sonar_device_lock:
                response = sonar_dev.transmitAngle(angle)
            if response and hasattr(response, 'data'):
                samples = np.frombuffer(response.data, dtype=np.uint8)
                n = min(len(samples), SONAR_SAMPLES)
                for a in range(angle, min(angle + SONAR_ANGLE_STEP, 400)):
                    scan_data[a, :n] = samples[:n]

        if sonar_scanning:
            size = 400
            sonar_img = np.zeros((size, size), dtype=np.uint8)
            for angle in range(400):
                theta = angle * 2 * np.pi / 400
                cos_t, sin_t = np.cos(theta), np.sin(theta)
                for r_idx in range(0, SONAR_SAMPLES, 3):
                    frac = r_idx / SONAR_SAMPLES
                    x = int(size / 2 + (frac * (size / 2) * cos_t))
                    y = int(size / 2 + (frac * (size / 2) * sin_t))
                    if 0 <= x < size and 0 <= y < size:
                        sonar_img[y, x] = scan_data[angle, r_idx]
            colored = cv2.applyColorMap(sonar_img, cv2.COLORMAP_JET)

            with sonar_display_lock:
                sonar_display = colored.copy()

            os.makedirs('sonar_data', exist_ok=True)
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            np.save(f'sonar_data/scan_{ts}.npy', scan_data)
            cv2.imwrite(f'sonar_data/scan_{ts}.png', colored)
            print(f"Scan saved: sonar_data/scan_{ts}")

if __name__ == "__main__":
    print("Close QGroundControl if it's open!")
    print()
    print("Controls:")
    print("  W/S     = Forward / Backward")
    print("  A/D     = Strafe Left / Right")
    print("  Space/C = Ascend / Descend")
    print("  Q/E     = Rotate Left / Right")
    print("  L       = Toggle lights")
    print("  P       = Toggle arm/disarm")
    print("  R       = Single sonar ping (forward)")
    print("  T       = Toggle continuous sonar scanning")
    print("  ESC     = Stop and exit")
    print()

    rov = BlueROV(
        rov_ip='192.168.2.1',
        rov_port='14550',
        gripper_servo_n=2,
        lights_servo_n=13,
        camera_port=5600
    )

    with rov:
        _rov_ref = rov
        atexit.register(emergency_stop)
        signal.signal(signal.SIGTERM, _signal_handler)
        signal.signal(signal.SIGHUP, _signal_handler)

        rov.set_lights(0)

        try:
            sonar = Ping360()
            sonar.connect_udp(SONAR_IP, SONAR_PORT)
            if sonar.initialize():
                sonar.set_gain_setting(1)
                sonar.set_transmit_duration(80)
                sonar.set_sample_period(SONAR_SAMPLE_PERIOD)
                sonar.set_transmit_frequency(750)
                sonar.set_number_of_samples(SONAR_SAMPLES)
                print(f"Ping360 sonar connected (gain=1, freq=750kHz, range~{SONAR_RANGE_M}m)")
            else:
                print("Ping360 found but failed to initialize")
                sonar = None
        except Exception as e:
            print(f"Sonar not available ({e})")
            sonar = None

        sonar_thread = None
        if sonar:
            sonar_thread = threading.Thread(target=sonar_loop, args=(sonar,))
            sonar_thread.daemon = True
            sonar_thread.start()

        print("Press P to arm. ESC to quit.")

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.start()

        last_heartbeat = time.time()
        ping_snapshot_time = 0

        try:
            while running:
                hb = rov.autopilot.recv_match(type='HEARTBEAT', blocking=False)
                if hb:
                    last_heartbeat = time.time()
                elif time.time() - last_heartbeat > HEARTBEAT_TIMEOUT:
                    print("\n*** CONNECTION LOST ***")
                    emergency_stop()
                    break

                x, y, z, yaw = get_movement()
                rov.move(x, y, z, yaw)
                rov.set_lights(100 if lights_on else 0)

                # Live camera feed (must be on main thread for macOS)
                frame, ret = rov.get_image()
                if ret:
                    cv2.imshow('BlueROV Camera', frame)

                # Live sonar display from background scan thread
                with sonar_display_lock:
                    if sonar_display is not None:
                        cv2.imshow('Ping360 Sonar', sonar_display)
                        sonar_display = None

                # Auto-close ping snapshot after a few seconds
                if ping_snapshot_time and time.time() - ping_snapshot_time > PING_DISPLAY_SECONDS:
                    cv2.destroyWindow('Sonar Ping')
                    ping_snapshot_time = 0

                if 'l' in keys_pressed:
                    keys_pressed.discard('l')
                    lights_on = not lights_on
                    rov.set_lights(100 if lights_on else 0)
                    print(f"Lights {'ON' if lights_on else 'OFF'}")

                if 'r' in keys_pressed:
                    keys_pressed.discard('r')
                    if sonar:
                        with sonar_device_lock:
                            response = sonar.transmitAngle(0)
                        if response and hasattr(response, 'data'):
                            data = np.frombuffer(response.data, dtype=np.uint8)
                            strongest = int(data.max()) if len(data) else 0
                            os.makedirs('sonar_data', exist_ok=True)
                            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
                            np.save(f'sonar_data/ping_{ts}.npy', data)
                            ping_img = render_ping(data)
                            cv2.imwrite(f'sonar_data/ping_{ts}.png', ping_img)
                            cv2.imshow('Sonar Ping', ping_img)
                            ping_snapshot_time = time.time()
                            print(f"Ping: {len(data)} samples, strongest: {strongest} — saved sonar_data/ping_{ts}")
                        else:
                            print("Sonar: no response")
                    else:
                        print("Sonar not connected")

                if 't' in keys_pressed:
                    keys_pressed.discard('t')
                    if sonar:
                        sonar_scanning = not sonar_scanning
                        print(f"Continuous sonar {'ON' if sonar_scanning else 'OFF'}")
                        if not sonar_scanning:
                            cv2.destroyWindow('Ping360 Sonar')
                    else:
                        print("Sonar not connected")

                if 'p' in keys_pressed:
                    keys_pressed.discard('p')
                    armed = not armed
                    if armed:
                        rov.arm()
                        print("ARMED")
                    else:
                        rov.move(0, 0, 0, 0)
                        rov.disarm()
                        print("DISARMED")

                cv2.waitKey(50)

        except KeyboardInterrupt:
            pass

        print("\nStopping...")
        running = False
        rov.move(0, 0, 0, 0)
        rov.set_lights(0)
        rov.disarm()
        sonar_scanning = False
        listener.stop()
        if sonar_thread:
            sonar_thread.join(timeout=2)
        cv2.destroyAllWindows()
        print("Done.")
