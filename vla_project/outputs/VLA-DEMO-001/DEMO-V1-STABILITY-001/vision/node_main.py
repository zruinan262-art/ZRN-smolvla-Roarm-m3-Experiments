import sys
import signal
import rclpy
from rclpy.signals import SignalHandlerOptions

signal.signal(signal.SIGINT, signal.default_int_handler)
rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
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
