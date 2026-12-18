# Carries the source image timestamp and optical frame, even on a stale heartbeat.
std_msgs/Header header
string frame_status
float32 receive_fps
float32 processing_ms
Detection[] detections
