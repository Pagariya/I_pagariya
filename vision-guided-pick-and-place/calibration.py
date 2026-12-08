import numpy as np


# Calibration correspondences from the assignment
PIXEL_POINTS = np.array([
    [100, 100],
    [540, 100],
    [540, 380],
    [100, 380]
], dtype=float)

ROBOT_POINTS = np.array([
    [150, -150],
    [150, 70],
    [290, 70],
    [290, -150]
], dtype=float)


class CameraCalibration:
    def __init__(self):
        # Add a column of ones for translation 
        pixel_homogeneous = np.column_stack([
            PIXEL_POINTS,
            np.ones(len(PIXEL_POINTS))
        ])

        # Solve least-squares affine transformation:
        # [u, v, 1] multiplied with transformation matrix = [x, y]
        self.matrix, _, rank, _ = np.linalg.lstsq(
            pixel_homogeneous,
            ROBOT_POINTS,
            rcond=None
        )
        print("Transformation matrix" , self.matrix)

        if rank < 3:
            raise ValueError("Degenerate calibration points")

    def pixel_to_robot(self, u, v):
        """Convert pixel coordinates into robot XY (mm)."""
        #adding 1.0 in end of array to create homogenous coordinates which can be multiplied with tansformation matrix
        pixel = np.array([u, v, 1.0])

        x, y = pixel @ self.matrix

        return float(x), float(y)

    def image_angle_to_robot(self, angle_deg):
        """
        Transform the objects image direction to robot frame using Linear part of affine transform matrix
        """
        theta = np.deg2rad(angle_deg)

        # Direction vector in image coordinates.
        direction = np.array([
            np.cos(theta),
            np.sin(theta)
        ])

        # Extract linear part of affine transform (translation part not needed)
        # self.matrix maps row vectors [u,v,1] to [x,y].
        A = self.matrix[:2, :]

        robot_direction = direction @ A

        robot_angle = np.degrees(
            np.arctan2(
                robot_direction[1],
                robot_direction[0]
            )
        )

        # since rectangle  is symmetric, for e.g 30° is same orientation as 210° we noramlize it to (−90° to +90°)
        return float((robot_angle + 90) % 180 - 90)

    def generate_poses(self, u, v, angle_deg):
        """Generate pick and approach poses."""
        x, y = self.pixel_to_robot(u, v)
        yaw = self.image_angle_to_robot(angle_deg)

        pick_pose = (x, y, 20.0, yaw)
        approach_pose = (x, y, 70.0, yaw) #70 mm = 50 mm above pick pose

        return pick_pose, approach_pose
