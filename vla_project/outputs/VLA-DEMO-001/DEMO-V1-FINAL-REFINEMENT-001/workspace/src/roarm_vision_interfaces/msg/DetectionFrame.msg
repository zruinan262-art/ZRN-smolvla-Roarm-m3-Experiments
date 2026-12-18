# Carries the source image timestamp and optical frame, even on a stale heartbeat.
std_msgs/Header header
string frame_status
float32 receive_fps
float32 processing_ms
Detection[] detections
# Exact CameraInfo already paired and validated against the source image.
sensor_msgs/CameraInfo camera_info
