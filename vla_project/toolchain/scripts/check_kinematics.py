import argparse
import importlib.util
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pinocchio as pin


def run(urdf, reference, fixtures, output):
    model = pin.buildModelFromUrdf(str(urdf))
    tree = ET.parse(urdf)
    joints = {joint.attrib["name"]: joint for joint in tree.findall("./joint")}
    names = list(model.names)[1:]
    assert model.nq == model.nv == len(names) == 6
    tcp = model.getFrameId("hand_tcp")
    assert tcp < len(model.frames)
    spec = importlib.util.spec_from_file_location("historical_fk", reference)
    historical = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(historical)
    chain = historical.chain_from_urdf(urdf, "hand_tcp")
    data = model.createData()
    fixture = json.loads(fixtures.read_text())
    results = []
    for raw in fixture["joint_states_rad"]:
        q_by_name = dict(zip(fixture["fixture_joint_names"],raw,strict=True))
        q = np.array([q_by_name[name] for name in names])
        pin.framesForwardKinematics(model, data, q)
        pose = data.oMf[tcp].copy()
        actual = pin.computeFrameJacobian(model, data, q, tcp, pin.ReferenceFrame.LOCAL)
        numeric = np.zeros_like(actual)
        delta = 1e-6
        for j in range(model.nv):
            tangent = np.eye(model.nv)[j] * delta
            pin.framesForwardKinematics(model, data, pin.integrate(model, q, tangent))
            plus = pin.log6(pose.inverse() * data.oMf[tcp]).vector.copy()
            pin.framesForwardKinematics(model, data, pin.integrate(model, q, -tangent))
            minus = pin.log6(pose.inverse() * data.oMf[tcp]).vector.copy()
            numeric[:,j] = (plus - minus)/(2*delta)
        old = historical.fk(chain, q_by_name)
        error = float(np.max(np.abs(pose.homogeneous-old)))
        jacobian_error = float(np.max(np.abs(actual-numeric)))
        assert error < 1e-10 and jacobian_error < 1e-7
        results.append(dict(q_rad=q.tolist(),pose=pose.homogeneous.tolist(),jacobian=actual.tolist(),
                            historical_fk_max_abs=error, finite_diff_max_abs=jacobian_error))
    grip = joints["link5_to_gripper_link"]
    report = dict(model="GENERIC_M3_URDF", end_effector="hand_tcp", root=model.frames[1].name,
                  nq=model.nq,nv=model.nv,joints=names,
                  fixed=[name for name,j in joints.items() if j.attrib["type"]=="fixed"],
                  mimic=[name for name,j in joints.items() if j.find("mimic") is not None],
                  gripper={"axis":grip.find("axis").attrib,"limits":grip.find("limit").attrib},
                  jacobian_frame="LOCAL", rows=results)
    output.write_text(json.dumps(report,indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("urdf","reference","fixtures","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    run(args.urdf,args.reference,args.fixtures,args.output)
