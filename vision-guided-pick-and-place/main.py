import cv2
from pathlib import Path
from robot import FakeRobot, RobotError, GripFailure
from camera import detect_objects
from calibration import CameraCalibration
from visualization import animate_robot

# Keep image paths relative to the project folder
IMAGE_DIR = Path(__file__).resolve().parent / "images"


def run_robot_simulation(detections, calibration):
    # Set up the simulated robot and its motion limits
    robot = FakeRobot(
        motion_delay=0.1,
        motion_timeout=2.0,
        max_grip_attempts=3
    )

    home_pose = (220, -40, 150, 0)
    objects = []

    print("\n========== ROBOT SIMULATION ==========")
    # Process each detected object one at a time
    for i, obj in enumerate(detections, 1):
        u, v = obj["center"]
        # Convert the detected pixel position and angle into robot poses
        pick, approach = calibration.generate_poses(
            u, v, obj["angle_deg"]
        )
        #different pick pose for each object 
        place = (350, -100 + 40 * (i - 1), 20.0, pick[3])

        objects.append({
            "id": i,
            "x": pick[0],
            "y": pick[1],
            "yaw": pick[3],
            "place_x": place[0],
            "place_y": place[1]
        })

        try:
            # Run the pick-and-place cycle, then return home
            robot.pick_and_place(pick, approach, place, object_id=i)
            print(f"[SUCCESS] Object {i} placed")
            robot.return_home(home_pose)

        except GripFailure as exc:
            # GripperFailure exception
            print(f"[SKIP] Object {i}: {exc}")
            robot.return_home(home_pose)

        except RobotError as exc:
            # RobotError exception
            print(f"[ABORT] Object {i}: {exc}")
            break

    return robot, objects


def main():
    # Create the image folder if it does not exist
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    # Load the test image
    image_path = IMAGE_DIR / "test.jpg"
    image = cv2.imread(str(image_path))

    if image is None:
        raise RuntimeError(f"Cannot read image: {image_path}")

    # Calibration assumes a 640x480 image
    height, width = image.shape[:2]
    if (width, height) != (640, 480):
        raise ValueError(f"Expected 640x480, got {width}x{height}")

    # Detect and annotate objects
    detections, annotated = detect_objects(image)
    calibration = CameraCalibration()

    print(f"\nDetected {len(detections)} objects")
    
    cv2.imshow("Detected Objects", annotated)
    # Print the detected positions and corresponding robot poses
    for i, obj in enumerate(detections, 1):
        u, v = obj["center"]
        angle = obj["angle_deg"]
        pick, approach = calibration.generate_poses(u, v, angle)

        print(f"\nObject {i}: center=({u:.1f}, {v:.1f}), angle={angle:.1f}")
        print("Pick:", tuple(round(x, 2) for x in pick))
        print("Approach:", tuple(round(x, 2) for x in approach))

    if detections:
        # Run the simulated pick-and-place sequence
        robot, objects = run_robot_simulation(detections, calibration)

        print("\nFinal state:", robot.state.name)
        print("Final pose:", robot.pose)
        #visualization GIF
        animate_robot(
            objects,
            robot.events,
            save_path=IMAGE_DIR / "robot_simulation.gif"
        )
    else:
        print("[WARNING] No objects detected")

  


if __name__ == "__main__":
    main()
