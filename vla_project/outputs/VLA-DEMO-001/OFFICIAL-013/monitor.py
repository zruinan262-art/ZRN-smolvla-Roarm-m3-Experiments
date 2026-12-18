"""本机定位监视器，只显示 ROS 输出的测量和估计。"""
import signal
import tkinter as tk
from tkinter import ttk

from cv_bridge import CvBridge
from PIL import Image, ImageTk
import rclpy
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Image as RosImage

from roarm_vision_interfaces.msg import LocalizationFrame
from wire import LOCALIZATION, RAW, ROOT, stamp_ns


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("localization_monitor")
    quit_requested = False

    def stop(_signal, _frame):
        nonlocal quit_requested
        quit_requested = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    bridge = CvBridge()
    window = tk.Tk()
    window.title("RoArm Localization - SYNTHETIC_RENDERED_RGB")
    window.geometry("+25+45")
    status = tk.StringVar(value="Waiting for localization")
    ttk.Label(window, textvariable=status, padding=8, width=86).grid(row=0, column=0, columnspan=2, sticky="ew")
    canvases, images = [], [None, None]
    for i, title in enumerate(("SYNTHETIC_RENDERED_RGB", "OpenCV detections")):
        panel = ttk.LabelFrame(window, text=title, padding=4)
        panel.grid(row=1, column=i, padx=4, pady=4)
        canvas = tk.Canvas(panel, width=320, height=240, highlightthickness=0, background="#12171c")
        canvas.pack()
        canvases.append((canvas, canvas.create_image(0, 0, anchor="nw")))

    def show_image(index, msg):
        images[index] = ImageTk.PhotoImage(Image.fromarray(bridge.imgmsg_to_cv2(msg, "rgb8")))
        canvas, item = canvases[index]
        canvas.itemconfigure(item, image=images[index])

    def show_result(msg):
        source = stamp_ns(msg.source_header)
        tf_ns = msg.tf_timestamp.sec*10**9+msg.tf_timestamp.nanosec
        k = msg.camera_k
        lines = [f"{msg.frame_status}  |  World estimates (m)  |  Known center-height planes",
                 f"Image {source} ns  |  TF {tf_ns} ns",
                 f"fx {k[0]:.1f}  fy {k[4]:.1f}  cx {k[2]:.1f}  cy {k[5]:.1f}  |  {msg.world_frame}"]
        for row in msg.estimates:
            prefix = f"#{row.detection_id}  {row.color} {row.shape}  ({row.center_u:.1f}, {row.center_v:.1f})"
            if row.localization_status == "VALID":
                lines.append(f"{prefix}  ({row.estimated_x:.4f}, {row.estimated_y:.4f}, {row.estimated_z:.4f})")
            else:
                lines.append(f"{prefix}  {row.localization_status}")
        status.set("\n".join(lines))
        if msg.frame_status != "LOCALIZED_FRAME":
            canvas, item = canvases[1]
            canvas.itemconfigure(item, image="")

    node.create_subscription(RosImage, RAW, lambda msg: show_image(0, msg), 8)
    node.create_subscription(RosImage, ROOT+"/annotated", lambda msg: show_image(1, msg), 8)
    node.create_subscription(LocalizationFrame, LOCALIZATION, show_result, 8)

    def poll():
        if quit_requested:
            window.destroy()
            return
        for _ in range(12):
            rclpy.spin_once(node, timeout_sec=0.)
        window.after(18, poll)

    window.after(18, poll)
    try:
        window.mainloop()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
