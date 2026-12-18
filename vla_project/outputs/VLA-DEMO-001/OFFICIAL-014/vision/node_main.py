import sys
import rclpy

rclpy.init()
if sys.argv[1] == "detector":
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
