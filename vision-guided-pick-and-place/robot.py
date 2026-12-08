import time
import threading
from enum import Enum, auto

#define robot states 
class RobotState(Enum):
    IDLE = auto()
    MOVING = auto()
    GRIPPING = auto()
    RELEASING = auto()
    COMPLETE = auto()
    ERROR = auto()
    ESTOP = auto()

#defining error states 
class RobotError(Exception): pass
class EmergencyStop(RobotError): pass
class MotionTimeout(RobotError): pass
class GripFailure(RobotError): pass


class FakeRobot:
    """Convert pixel coordinates into robot XY (mm)."""

    def __init__(self, motion_delay=0.2, motion_timeout=2.0,
                 max_grip_attempts=3, grip_success_sequence=None):
        self.state = RobotState.IDLE
        self.pose = None
        self.gripper_closed = False
        self.holding_object = False
        #simulating delay in motion
        self.motion_delay = motion_delay
        self.motion_timeout = motion_timeout
        #max. attempt possible 
        self.max_grip_attempts = max_grip_attempts
        #store predefined grip results to simulate success or failure
        if grip_success_sequence is not None:
            self.grip_results = iter(grip_success_sequence)
        else:
            self.grip_results = None 
        #thread-safe flag to request emergency stop during robot movement        
        self._estop = threading.Event()
        self.history, self.events = [], []
        self.active_object = None

    def log(self, message):
        """ Simulated logging function """
        self.history.append(message)
        print(message)

    def record(self, action):
        """ Simulated current robot data recording function """
        self.events.append({
            "action": action,
            "state": self.state.name,
            "pose": self.pose,
            "gripper_closed": self.gripper_closed,
            "holding_object": self.holding_object,
            "object_id": self.active_object
        })

    def check_estop(self):
        """ Check estop flag """
        if self._estop.is_set():
            self.state = RobotState.ESTOP
            raise EmergencyStop("Emergency stop activated")

    def emergency_stop(self):
        """ function to set emergency flag """
        self._estop.set()
        self.state = RobotState.ESTOP
        self.log("[ESTOP] Emergency stop requested")
        self.record("ESTOP")

    def reset_estop(self):
        """ function to reset emergency flag """
        self._estop.clear()
        self.state = RobotState.IDLE
        self.record("IDLE")

    def _wait(self, duration):
        #waiting with a timeout for the part
        start = time.monotonic()
        while time.monotonic() - start < duration:
            # continuously check when eStop is pressed
            self.check_estop()
            # if motion timeout detected raise Error
            if time.monotonic() - start >= self.motion_timeout:
                self.state = RobotState.ERROR
                raise MotionTimeout("Operation timed out")
            time.sleep(0.01)
        self.check_estop()

    def move_to(self, pose):
        self.check_estop()
        if len(pose) != 4:
            raise ValueError("Pose must be (x, y, z, yaw)")

        self.state = RobotState.MOVING
        self.log(f"[MOVE] Target: {pose}")
        try:
            
            self._wait(self.motion_delay)
        except MotionTimeout:
            self.record("MOTION_TIMEOUT")
            raise

        self.pose = tuple(map(float, pose))
        self.record("MOVE")
        self.log("[MOVE] Target reached")

    def open_gripper(self):
        """ function to open the gripper """
        self.check_estop()
        self.state = RobotState.RELEASING
        self._wait(0.1)
        self.gripper_closed = self.holding_object = False
        self.record("OPEN")
        self.log("[GRIPPER] Open")

    def close_gripper(self):
        """ function to close the gripper """
        self.check_estop()
        self.state = RobotState.GRIPPING
        self._wait(0.1)
        self.gripper_closed = True
        if self.grip_results is not None:
            success = next(self.grip_results, False)
        else:
            success = True
        self.holding_object = success
        self.record("GRIP_SUCCESS" if success else "GRIP_FAILED")
        self.log(f"[GRIPPER] Object detected: {success}")
        return success

    def pick_and_place(self, pick_pose, approach_pose, place_pose, object_id=None):
        """ function for pick and place operation """
        #check eStop flag first 
        self.check_estop()
        self.active_object = object_id
        self.state = RobotState.IDLE
        self.record("START")

        try:
            self.open_gripper()
            self.move_to(approach_pose)

            for attempt in range(1, self.max_grip_attempts + 1):
                self.move_to(pick_pose)
                self.log(f"[GRIP] Attempt {attempt}")
                #the function returns if gripping was successful 
                if self.close_gripper():
                    break

                if attempt < self.max_grip_attempts:
                    self.open_gripper()
                    self.move_to(approach_pose)
            else:
                #if all three gripping failure raise exception
                self.open_gripper()
                self.move_to(approach_pose)
                raise GripFailure("Grip retries exhausted")

            self.move_to(approach_pose)
            place_approach = (
                place_pose[0], place_pose[1],
                place_pose[2] + 50, place_pose[3]
            )
            #placing routine
            self.move_to(place_approach)
            self.move_to(place_pose)
            self.open_gripper()
            self.move_to(place_approach)

            self.state = RobotState.COMPLETE
            self.record("COMPLETE")
            self.log("[SUCCESS] Pick and place complete")
            return True
        #exception handling
        except EmergencyStop:
            self.state = RobotState.ESTOP
            self.record("ABORT")
            raise
        #exception handling        
        except RobotError as exc:
            self.state = RobotState.ERROR
            self.record("ERROR")
            self.log(f"[ERROR] {exc}")
            raise

    def return_home(self, home_pose):
        """ function to move to home """
        self.check_estop()
        self.move_to(home_pose)
        self.state = RobotState.IDLE
        self.active_object = None
        self.record("HOME")
        self.log("[ROBOT] Home reached. State: IDLE")

