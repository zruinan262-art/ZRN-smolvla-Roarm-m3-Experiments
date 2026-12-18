"""分进程启动，相机实现不进入定位或检测进程。"""
import argparse
import rclpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("camera", "detector", "localizer"))
    args = parser.parse_args()
    rclpy.init()
    if args.role == "camera":
        from camera import Camera, make_frame
        node = Camera()
        frame = make_frame()
        node.create_timer(1/15, lambda: node.send(frame))
    elif args.role == "detector":
        from detector_node import Detector
        node = Detector()
    else:
        from localizer import Localizer
        node = Localizer()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
