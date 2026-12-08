import threading
import time

import pytest

from robot import (
    FakeRobot,
    RobotState,
    EmergencyStop,
    MotionTimeout,
    GripFailure
)


PICK = (220, -40, 20, 0)
APPROACH = (220, -40, 70, 0)
PLACE = (350, 100, 20, 0)


def test_successful_pick_and_place():
    """
      Unit test for successful pick and place
    """
    robot = FakeRobot(motion_delay=0)

    assert robot.pick_and_place(PICK, APPROACH, PLACE)
    assert robot.state == RobotState.COMPLETE
    assert robot.holding_object is False


def test_grip_retry():
    """
        Unit test for gripper retry
    """
    robot = FakeRobot(
        motion_delay=0,
        grip_success_sequence=[False, True]
    )

    assert robot.pick_and_place(PICK, APPROACH, PLACE)

    assert any(
        "Attempt 2" in message
        for message in robot.history
    )


def test_grip_failure():
    """
        Unit test for 3 consecutive gripper failure
    """
    robot = FakeRobot(
        motion_delay=0,
        max_grip_attempts=3,
        grip_success_sequence=[False, False, False]
    )
    #expecting Grip failure exception after 3 failures
    with pytest.raises(GripFailure):
        robot.pick_and_place(PICK, APPROACH, PLACE)

    assert robot.state == RobotState.ERROR


def test_motion_timeout():
    robot = FakeRobot(
        motion_delay=0.2,
        motion_timeout=0.05
    )

    with pytest.raises(MotionTimeout):
        robot.move_to(APPROACH)


def test_emergency_stop():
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
