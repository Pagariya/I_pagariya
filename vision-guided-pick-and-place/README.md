## VISION GUIDED PICK AND PLACE APPLICATION

A Python prototype for detecting rectangular parts in a top-view image, transforming their image coordinates into robot-frame pick poses, and executing a simulated pick-and-place sequence. The implementation uses a software-only robot interface; no physical robot or safety controller is connected.

## Setup and execution

**Requirements:** Python 3.10+; a Windows, Linux, or macOS environment; The test image with objects is provided in `images/test.jpg` folder. The code was tested on Visual Studio Code. 

## Instructions for Running the Application

Before running the application, extract the ZIP file into a folder named vision-guided-pick-and-place and open the extracted vision-guided-pick-and-place folder in Visual Studio Code.

All commands provided below must be executed from the project's root directory. Ensure that the terminal's present working directory is:

...\vision-guided-pick-and-place

You can verify the current working directory using pwd in the VS Code terminal.

Once you are in the correct directory, follow the setup, execution, and testing instructions below in the given order.

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

 run:

```bash
python main.py
```

Run the unit tests in one command:

```bash
python -m pytest tests/ -v
```

The application detects objects and produces an annotated image in `/images` folder; the optional visualization will also produce `images/robot_simulation.gif`.


## Design decisions and coordinate transformation

The vision stage extracts rectangular-object centers `(u, v)` and in-plane orientations from a top-view image. A planar **affine mapping** converts image coordinates (pixels) to robot coordinates (millimetres), using the four correspondence pairs specified in the assignment. A least-squares affine fit can also accommodate additional calibration correspondences.

For the supplied calibration data, the mapping simplifies (within floating-point precision) to:

```text
x_robot [mm] = 100 + 0.5 * v_pixel
 y_robot [mm] = -200 + 0.5 * u_pixel
```

Equivalently, using column vectors:

```text
[x]   [0    0.5   100] [u]
[y] = [0.5  0    -200] [v]
[1]   [0    0       1] [1]
```

The upper-left 2×2 linear block transforms **direction vectors**, without translation. For an image-axis direction `d_img = [cos(theta_img), sin(theta_img)]`, the robot-frame direction is `d_robot = A @ d_img`; the robot yaw is `degrees(atan2(d_robot[1], d_robot[0]))`. For a rectangular object's **unoriented major axis**, yaw can be normalized into `[-90°, 90°)` using `(yaw + 90) % 180 - 90`. This 180° equivalence is valid only when the part/gripper geometry makes the two directions interchangeable.

The robot pick pose is `(x, y, 20 mm, yaw)` and the approach pose is `(x, y, 70 mm, yaw)`, i.e., 50 mm above the pick pose. 

The fake robot implements discrete operation states, grip-result injection for retry testing, operation timeouts, event logging, and a thread-signalled software emergency-stop flag. A failed grip is retried up to two additional times (three attempts total); exhaustion raises `GripFailure` and transitions the simulation into an error state. The simulated E-stop is checked during waiting/motion and propagates an `EmergencyStop` exception to abort the cycle. **This is not a safety-rated emergency-stop implementation**, and its polling interval is not a guaranteed stopping latency.

### Thread-based emergency-stop test

The E-stop request can be raised from a **separate Python thread** while the main thread is inside `move_to()`, so the caller does not have to wait for the simulated move to return before requesting a stop. A `threading.Event` communicates the request; `_wait()` polls `check_estop()` approximately every 10 ms and raises `EmergencyStop` when set. The test uses a 500 ms simulated motion and triggers the flag after 50 ms, then asserts that movement was interrupted and the robot entered `ESTOP`:

```python
robot = FakeRobot(motion_delay=0.5)

def trigger_estop():
    time.sleep(0.05)
    robot.emergency_stop()

thread = threading.Thread(target=trigger_estop)
thread.start()
try:
    with pytest.raises(EmergencyStop):
        robot.move_to(APPROACH)
finally:
    thread.join()
assert robot.state == RobotState.ESTOP
```

This demonstrates **non-blocking stop-request signalling relative to the movement call**, not asynchronous preemption of arbitrary robot-controller commands: the simulated motion is interrupted only at a cooperative E-stop check. In a hardware implementation, stopping must be enforced by the robot's safety-rated controller, independent of Python thread scheduling; releasing the E-stop must never automatically resume the interrupted cycle.

### Visualization disclosure

The optional robot-motion visualization was **AI-generated as a demonstration aid** and may contain implementation, timing, trajectory, or graphical errors. It should not be interpreted as a validated kinematic/dynamic model, proof of collision avoidance, or evidence of physical robot behavior. The annotated camera image and programmatic tests are the primary verifiable outputs.

## Part 4 — Written questions

**1. Which edge cases and error-handling methods would you integrate, and how?**  
I would validate camera/frame availability, image dimensions, contour quality, overlapping or partially occluded parts, and ambiguous rectangle orientations before issuing a pick pose; acquisition failures should use bounded retries and explicit diagnostics. I would reject targets outside calibrated/workspace bounds, monitor motion deadlines and gripper feedback, and use typed exceptions with recorded state transitions so that a failed operation cannot silently continue. Before hardware deployment, I would additionally validate calibration residuals, tool-center-point offsets, collision-free approach/retract paths, and safety-controller status.

**2. A robot consistently picks 2 mm away from the target. Where do you look first?**  
First, I would quantify the error vector in robot coordinates over multiple positions and inspect the pixel-to-robot calibration, coordinate-frame conventions, image scaling/cropping, and any systematic bias in the detected object centers. I would then verify the tool-center-point (TCP), camera mounting/extrinsics, work-plane height; a nearly constant offset suggests a translation/TCP bias, whereas a position-dependent error suggests scale, rotation, distortion, or calibration-model mismatch. I would correct the underlying transform and revalidate against independent measured points rather than inserting an unexplained 2 mm compensation.

**3. What should the software do when an emergency stop is released?**  
Releasing an E-stop must **not** automatically restart robot motion or resume an interrupted pick-and-place cycle. The system should remain inhibited until the safety system confirms a safe state, faults are acknowledged, and a deliberate operator reset/restart is performed; the application should then recheck robot position, gripper/part state, and workcell readiness before planning a fresh recovery sequence. The software flag in this prototype models the stop request only and is not a substitute for a safety-rated stop and reset chain.

## Scope and next steps

This is a software-only prototype. Before commissioning on hardware, I would integrate a real robot API and independent safety controls; perform intrinsic/extrinsic camera calibration with residual/error analysis; add workspace, trajectory, and collision checks; verify actual gripper feedback and part presence; and test recovery from interrupted cycles. Any simulated visualization should be validated against robot-controller feedback rather than used as a source of truth.
