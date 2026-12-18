"""订阅实际 ROS 图像和检测消息的本机 Tk 监视器。"""
import signal
import tkinter as tk
from tkinter import ttk

from cv_bridge import CvBridge
from PIL import Image, ImageTk
import rclpy
from sensor_msgs.msg import Image as RosImage
from rclpy.signals import SignalHandlerOptions

from roarm_vision_interfaces.msg import DetectionFrame
from wire import RAW, RESULT, ROOT, stamp_ns


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    interrupted = False

    def stop(_signal, _frame):
        nonlocal interrupted
        interrupted = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    node = rclpy.create_node("vision_monitor")
    bridge = CvBridge()
    window = tk.Tk()
    window.title("RoArm Vision - SYNTHETIC_RENDERED_RGB")
    window.columnconfigure(0, weight=1)
    window.columnconfigure(1, weight=1)
    status = tk.StringVar(value="Waiting for image")
    ttk.Label(window, textvariable=status, padding=8).grid(row=0, column=0, columnspan=2, sticky="ew")
    captures = [None]*4
    panels = []
    for i, title in enumerate(("Raw RGB", "Detected Objects", "Red Mask", "Blue Mask")):
        box = ttk.LabelFrame(window, text=title, padding=4)
        box.grid(row=1+i//2, column=i%2, padx=6, pady=4, sticky="nsew")
        canvas = tk.Canvas(box, width=320, height=240, highlightthickness=0, background="#14181c")
        canvas.pack()
        panels.append((canvas, canvas.create_image(0, 0, anchor="nw")))

    def refresh_image(index, msg):
        data = bridge.imgmsg_to_cv2(msg, "mono8" if msg.encoding == "mono8" else "rgb8")
        captures[index] = ImageTk.PhotoImage(Image.fromarray(data))
        canvas, item = panels[index]
        canvas.itemconfigure(item, image=captures[index])

    def refresh_result(msg):
        if msg.frame_status != "VALID_FRAME":
            for canvas, item in panels[1:]:
                canvas.itemconfigure(item, image="")
        stamp = stamp_ns(msg.header)
        lines = [f"SYNTHETIC_RENDERED_RGB   |   {msg.frame_status}   |   {msg.receive_fps:.1f} FPS"
                 f"   |   detections {len(msg.detections)}",
                 f"{msg.header.frame_id or '-'}   |   stamp {stamp//10**9}.{stamp%10**9:09d}"]
        lines.extend(f"#{d.detection_id}   {d.color}   {d.shape}   ({d.center_u:.1f}, {d.center_v:.1f})"
                     f"   {d.detection_status}" for d in msg.detections)
        status.set("\n".join(lines))

    for i, topic in enumerate((RAW, ROOT+"/annotated", ROOT+"/red_mask", ROOT+"/blue_mask")):
        node.create_subscription(RosImage, topic, lambda msg, ix=i: refresh_image(ix, msg), 5)
    node.create_subscription(DetectionFrame, RESULT, refresh_result, 8)

    def poll():
        if interrupted or not rclpy.ok():
            window.destroy()
            return
        for _ in range(12):
            rclpy.spin_once(node, timeout_sec=0)
        window.after(20, poll)

    window.after(10, poll)
    try:
        window.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
