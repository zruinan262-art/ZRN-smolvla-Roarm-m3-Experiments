"""Synthetic JointState publisher and offline CDR validation."""
import base64
import json
from pathlib import Path
import sys
import time

import rclpy
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import JointState

TOPIC="/sw_ext_setup_001/synthetic_joint_state"
NAMES=[f"synthetic_joint_{i}" for i in range(1,7)]


def publish():
    rclpy.init()
    node=rclpy.create_node("sw_ext_setup_001_synthetic")
    pub=node.create_publisher(JointState,TOPIC,10)
    try:
        for i in range(int(sys.argv[2])*20 if len(sys.argv)>2 else 300):
            if not rclpy.ok():
                break
            m=JointState()
            m.header.stamp=node.get_clock().now().to_msg()
            m.name=NAMES
            m.position=[j/10+i/200 for j in range(6)]
            m.velocity=[0.1]*6
            pub.publish(m)
            time.sleep(0.05)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


def validate(infile,outfile):
    samples=json.loads(infile.read_text())
    rows=[]
    for sample in samples:
        msg=deserialize_message(base64.b64decode(sample["cdr"]),JointState)
        assert list(msg.name)==NAMES and len(msg.position)==len(msg.velocity)==6
        stamp=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec
        assert all(abs(msg.position[j]-msg.position[0]-j/10)<1e-12 for j in range(6))
        rows.append(dict(stamp_ns=stamp, bridge_ns=int(sample["time_ns"]), position=list(msg.position),
                         velocity=list(msg.velocity)))
    assert len(rows)>=8
    assert all(a["stamp_ns"]<b["stamp_ns"] and a["bridge_ns"]<b["bridge_ns"]
               and a["position"][0]<b["position"][0] for a,b in zip(rows,rows[1:]))
    outfile.write_text(json.dumps(dict(domain=219,topic=TOPIC,names=NAMES,rows=rows),indent=2))


if __name__=="__main__":
    if sys.argv[1]=="publish":
        publish()
    else:
        validate(Path(sys.argv[2]),Path(sys.argv[3]))
