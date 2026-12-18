"""ROS 节点入口，按角色延迟导入。"""
import argparse

import rclpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("camera", "detector"))
    parser.add_argument("--case", choices=[f"V{i:02d}" for i in range(1, 12)], default="V01")
    parser.add_argument("--encoding", choices=("rgb8", "bgr8"), default="rgb8")
    parser.add_argument("--matrix", action="store_true")
    args = parser.parse_args()
    rclpy.init()
    if args.role == "camera":
        from camera_node import Camera
        node = Camera(args.case, args.encoding, args.matrix)
    else:
        from detector_node import Detector
        node = Detector()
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
