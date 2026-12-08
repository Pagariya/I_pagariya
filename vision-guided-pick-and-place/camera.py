import cv2
import numpy as np
from pathlib import Path


def detect_objects(image):
    """
    detect the rectangle object and annotate the image also outputs their positions and angles
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    #object segmentation using threshold used 150 by testing detection of wooden block
    _, binary = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)

    #finding object contour efficiently
    contours, _ = cv2.findContours(
        binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    detections = []
    #creating copy so we can annotate the image
    annotated = image.copy()

    for contour in contours:
        area = cv2.contourArea(contour)
        #removing noise
        if area < 350:
            continue

        rect = cv2.minAreaRect(contour)
        #getting center and width and height of rectangle
        (u, v), (w, h), _ = rect


        box = cv2.boxPoints(rect)
        #find longest edge
        edge = box[1] - box[0] if w >= h else box[2] - box[1]
        #calculate orientation angle of longest edge
        angle = np.degrees(np.arctan2(edge[1], edge[0]))
        #since rectangle  is symmetric, for e.g 30° is same orientation as 210° we noramlize it to (−90° to +90°)
        angle = (angle + 90) % 180 - 90
        #each detection has center, angle, area and 4 corner box points
        detections.append({
            "center": (float(u), float(v)),
            "angle_deg": float(angle),
            "area": float(area),
            "box": np.int32(box)
        })

    for i, obj in enumerate(detections, 1):
        u, v = obj["center"]
        #draw contour, circle and text on annotated image
        cv2.drawContours(annotated, [obj["box"]], 0, (0, 255, 0), 2)
        cv2.circle(annotated, (round(u), round(v)), 4, (0, 0, 255), -1)
        cv2.putText(
            annotated,
            f"#{i} ({u:.0f},{v:.0f}) {obj['angle_deg']:.1f}deg",
            (round(u), round(v) - 20),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 0, 0), 2
        )

    output = Path(__file__).resolve().parent / "images" / "annotated.jpg"
    output.parent.mkdir(parents=True, exist_ok=True)

    if not cv2.imwrite(str(output), annotated):
        raise RuntimeError(f"Cannot save image: {output}")

    return detections, annotated
