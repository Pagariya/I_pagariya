
import pytest
from calibration import CameraCalibration


@pytest.fixture
def calibration():
    return CameraCalibration()


@pytest.mark.parametrize(
    "pixel, expected",
    [
        ((100, 100), (150, -150)),
        ((540, 100), (150, 70)),
        ((540, 380), (290, 70)),
        ((100, 380), (290, -150)),
        ((320, 240), (220, -40)),
    ]
)
def test_pixel_to_robot(calibration, pixel, expected):
    result = calibration.pixel_to_robot(*pixel)
    assert result == pytest.approx(expected, abs=1e-6)


def test_pick_and_approach_heights(calibration):
    pick, approach = calibration.generate_poses(
        320, 240, 0
    )

    assert pick[2] == pytest.approx(20.0)
    assert approach[2] == pytest.approx(70.0)
    assert approach[2] - pick[2] == pytest.approx(50.0)


def test_image_angle_conversion(calibration):
    # Horizontal image axis maps to positive robot Y.
    assert calibration.image_angle_to_robot(0) == pytest.approx(
        -90.0, abs=1e-6
    )

    # Downward image axis maps to positive robot X.
    assert calibration.image_angle_to_robot(90) == pytest.approx(
        0.0, abs=1e-6
    )
