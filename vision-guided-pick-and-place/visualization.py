#AI generated not verified
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Rectangle
from matplotlib.transforms import Affine2D


def animate_robot(
    objects,
    events,
    save_path=None
):
    """
    objects: list of dictionaries:
      id, x, y, yaw, place_x, place_y

    events: FakeRobot.events
    """
    if not events:
        print("No robot events to animate")
        return

    fig, ax = plt.subplots(figsize=(10, 7))
    fig.subplots_adjust(bottom=0.18)

    # Collect all locations to set sensible axis limits.
    positions = [
        (obj["x"], obj["y"]) for obj in objects
    ] + [
        (obj["place_x"], obj["place_y"])
        for obj in objects
    ] + [
        (event["pose"][0], event["pose"][1])
        for event in events
        if event["pose"] is not None
    ]

    xs, ys = zip(*positions)
    ax.set_xlim(min(xs) - 45, max(xs) + 45)
    ax.set_ylim(min(ys) - 45, max(ys) + 45)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Robot X (mm)")
    ax.set_ylabel("Robot Y (mm)")
    ax.set_title("NEURA Pick-and-Place Simulation")
    ax.grid(alpha=0.25)

    # Draw target placement positions.
    for obj in objects:
        ax.plot(
            obj["place_x"],
            obj["place_y"],
            marker="s",
            markersize=12,
            markerfacecolor="none",
            markeredgecolor="tab:green",
            linestyle="None"
        )
        ax.text(
            obj["place_x"] + 8,
            obj["place_y"] + 8,
            f"P{obj['id']}",
            fontsize=9
        )

    # Object patches.
    patches = {}

    for obj in objects:
        patch = Rectangle(
            (-12, -7), 24, 14,
            facecolor="tab:blue",
            edgecolor="black",
            alpha=0.8
        )
        ax.add_patch(patch)
        patches[obj["id"]] = patch

    tcp_marker, = ax.plot(
        [], [], "ro", markersize=10,
        label="Robot TCP"
    )

    trail_line, = ax.plot(
        [], [], "--",
        color="tab:red",
        alpha=0.4
    )

    ax.legend(loc="upper left")

    status = fig.text(
        0.12, 0.06, "",
        fontsize=11,
        family="monospace"
    )

    # Object locations are replayed from the event stream.
    object_positions = {
        obj["id"]: (obj["x"], obj["y"])
        for obj in objects
    }
    object_angles = {
        obj["id"]: obj["yaw"]
        for obj in objects
    }

    trail_x = []
    trail_y = []

    
    def update(frame):
        event = events[frame]
        pose = event["pose"]
        obj_id = event["object_id"]
        action = event["action"]

        # Rebuild positions from the beginning for each frame.
        positions_now = {
            obj["id"]: (obj["x"], obj["y"])
            for obj in objects
        }
        angles_now = {
            obj["id"]: obj["yaw"]
            for obj in objects
        }

        path_x = []
        path_y = []

        for j, past in enumerate(events[:frame + 1]):
            p = past["pose"]
            oid = past["object_id"]

            if p is None:
                continue

            path_x.append(p[0])
            path_y.append(p[1])

            if past["holding_object"] and oid in positions_now:
                positions_now[oid] = (p[0], p[1])
                angles_now[oid] = p[3]

            if (
                past["action"] == "OPEN"
                and oid in positions_now
                and j > 0
                and events[j - 1]["holding_object"]
            ):
                positions_now[oid] = (p[0], p[1])

        trail_line.set_data(path_x, path_y)

        if pose is not None:
            tcp_marker.set_data([pose[0]], [pose[1]])
        else:
            tcp_marker.set_data([], [])

        for obj in objects:
            oid = obj["id"]
            ox, oy = positions_now[oid]

            patches[oid].set_transform(
                Affine2D()
                .rotate_deg(angles_now[oid])
                .translate(ox, oy)
                + ax.transData
            )

            patches[oid].set_facecolor(
                "tab:orange" if oid == obj_id else "tab:blue"
            )

        z_text = f"{pose[2]:.1f} mm" if pose else "N/A"

        status.set_text(
            f"Event: {frame + 1}/{len(events)}   "
            f"Action: {action}   "
            f"State: {event['state']}\n"
            f"Object: {obj_id}   "
            f"TCP Z: {z_text}   "
            f"Holding: {event['holding_object']}"
        )

        return (
            list(patches.values())
            + [tcp_marker, trail_line, status]
        )

        event = events[frame]
        pose = event["pose"]
        obj_id = event["object_id"]
        action = event["action"]

        if pose is not None:
            x, y, z, yaw = pose
            tcp_marker.set_data([x], [y])

            trail_x.append(x)
            trail_y.append(y)
            trail_line.set_data(trail_x, trail_y)

            # A held object follows the TCP in XY.
            if event["holding_object"] and obj_id in object_positions:
                object_positions[obj_id] = (x, y)
                object_angles[obj_id] = yaw

            # After release, retain its final XY position.
            if action == "OPEN" and obj_id in object_positions:
                # The first OPEN occurs before picking;
                # only move the object if it was held previously.
                if frame > 0 and events[frame - 1]["holding_object"]:
                    object_positions[obj_id] = (x, y)

        for obj in objects:
            oid = obj["id"]
            ox, oy = object_positions[oid]
            angle = object_angles[oid]

            patches[oid].set_transform(
                Affine2D()
                .rotate_deg(angle)
                .translate(ox, oy)
                + ax.transData
            )

            patches[oid].set_facecolor(
                "tab:orange"
                if oid == obj_id
                else "tab:blue"
            )

        z_text = f"{pose[2]:.1f} mm" if pose else "N/A"

        status.set_text(
            f"Event: {frame + 1}/{len(events)}   "
            f"Action: {action}   "
            f"State: {event['state']}\n"
            f"Object: {obj_id}   "
            f"TCP Z: {z_text}   "
            f"Holding: {event['holding_object']}"
        )

        return (
            list(patches.values())
            + [tcp_marker, trail_line, status]
        )

    animation = FuncAnimation(
        fig,
        update,
        frames=len(events),
        interval=400,
        repeat=False,
        blit=False
    )

    # Keep animation referenced until the window closes.
    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(
            parents=True, exist_ok=True
        )
        animation.save(
            str(save_path),
            writer="pillow",
            fps=3
        )
        print(f"Animation saved: {save_path}")

    plt.show()
    return animation
