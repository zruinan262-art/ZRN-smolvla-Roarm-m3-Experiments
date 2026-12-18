"""逐段审核归档的 VLA-M3S-V1 预测，只调用离线 MoveIt 检查器。"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from guard import OfflineGuard

HERE = Path(__file__).resolve().parent
OBS_ROOT = Path('/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001')
MAX_STEP_RAD = 0.005
MODEL_ORDER = [
    'base_link_to_link1', 'link1_to_link2', 'link2_to_link3',
    'link3_to_link4', 'link4_to_link5', 'link5_to_gripper_link',
]
SOURCE_ORDER = ['base.pos', 'shoulder.pos', 'elbow.pos', 'wrist.pos', 'roll.pos', 'gripper.pos']


def sample_path(start, waypoints):
    # 每段从本段起点线性插值，公共端点仅存一次。原始点及越限点均保留。
    points = [start]
    segment_spans = []
    for end in waypoints:
        steps = max(1, math.ceil(np.max(np.abs(end - points[-1])) / MAX_STEP_RAD))
        first = len(points) - 1
        points.extend(np.linspace(points[-1], end, steps + 1)[1:])
        segment_spans.append((first, len(points) - 1))
    return points, segment_spans


def numeric_review(start, actions, limits, hz):
    segments = np.diff(np.vstack((start, actions)), axis=0)
    change = np.abs(np.diff(segments, axis=0))
    outside = (actions < limits[:, 0]) | (actions > limits[:, 1])
    return dict(
        outside_waypoints=np.flatnonzero(outside.any(axis=1)).tolist(),
        outside_counts_by_joint=outside.sum(axis=0).tolist(),
        min_position=actions.min(axis=0).tolist(), max_position=actions.max(axis=0).tolist(),
        first_target_jump=segments[0].tolist(),
        max_internal_step=np.abs(segments[1:]).max(axis=0).tolist(),
        max_internal_rate_at_nominal_hz=(hz * np.abs(segments[1:]).max(axis=0)).tolist(),
        start_to_first_rate_if_one_tick=(hz * segments[0]).tolist(),
        max_finite_difference_acceleration_if_one_tick_start=(hz**2 * change.max(axis=0)).tolist(),
        segment_steps=segments.tolist(), internal_sample_span_s=(len(actions) - 1) / hz,
    )


def run_geometry(points):
    rows = '\n'.join(' '.join(map(str, point)) for point in points) + '\n'
    result = subprocess.run(
        ['bash', str(HERE / 'run_scene_check.sh'), '--audit-stdin'],
        input=rows, stdout=subprocess.PIPE, text=True, check=True,
    )
    samples = []
    for line in result.stdout.splitlines():
        fields = line.split('\t')
        if fields[0] == 'sample':
            _, index, bounded = fields
            if int(index) != len(samples) or bounded not in ('0', '1'):
                raise ValueError('invalid scene sample index or bounds field')
            samples.append({'in_bounds': bounded == '1', 'scene': [], 'strict_self': []})
        if fields[0] == 'contact':
            _, group, a, b = fields
            samples[-1][group].append(sorted((a, b)))
        if fields[0] == 'workspace':
            _, x, y, z, highest, tcp_inside, height_inside = fields
            coordinates = list(map(float, (x, y, z, highest)))
            if (not all(map(math.isfinite, coordinates))
                    or tcp_inside not in ('0', '1') or height_inside not in ('0', '1')
                    or 'tcp_m' in samples[-1]):
                raise ValueError('invalid workspace audit row')
            samples[-1].update(tcp_m=coordinates[:3], highest_mesh_z_m=coordinates[3],
                               tcp_inside=tcp_inside == '1', height_inside=height_inside == '1')
    if len(samples) != len(points) or any('tcp_m' not in sample for sample in samples):
        raise ValueError('scene checker did not return one result per sample')
    return samples


def geometry_summary(samples, spans):
    standard_pairs = Counter(tuple(pair) for sample in samples for pair in sample['scene'])
    strict_pairs = Counter(tuple(pair) for sample in samples for pair in sample['strict_self'])
    tcp = np.asarray([sample['tcp_m'] for sample in samples])
    return dict(
        sample_count=len(samples), segments=len(spans),
        outside_sample_count=sum(not a['in_bounds'] for a in samples),
        tcp_min_m=tcp.min(axis=0).tolist(), tcp_max_m=tcp.max(axis=0).tolist(),
        highest_mesh_z_m=max(sample['highest_mesh_z_m'] for sample in samples),
        tcp_outside_samples=sum(not sample['tcp_inside'] for sample in samples),
        above_ceiling_samples=sum(not sample['height_inside'] for sample in samples),
        segments_with_scene_contact=[
            i for i, (a, b) in enumerate(spans) if any(s['scene'] for s in samples[a:b + 1])],
        segments_with_strict_self_contact=[
            i for i, (a, b) in enumerate(spans) if any(s['strict_self'] for s in samples[a:b + 1])],
        scene_pair_sample_counts=[list(pair) + [count] for pair, count in sorted(standard_pairs.items())],
        strict_self_pair_sample_counts=[list(pair) + [count] for pair, count in sorted(strict_pairs.items())],
        segment_sample_index_ranges=spans,
        samples=samples,
    )


def model_start(wire, limits):
    """按 S 的空载开度换算离线起点，不改动模型预测或控制接口。"""
    if wire.shape != (6,) or not np.isfinite(wire).all():
        raise ValueError('expected six finite wire angles')
    opening = math.pi - wire[5]
    # 原厂闭合回报 π 保留到小数点后九位，仅消除这一处舍入误差。
    if abs(opening) <= 1e-8:
        opening = 0.
    start = np.r_[wire[:5], opening]
    if not np.all((limits[:, 0] <= start) & (start <= limits[:, 1])):
        raise ValueError('recorded start outside model joint limits')
    return start


def audit(folder):
    workspace_bytes = (HERE / 'workspace.json').read_bytes()
    workspace_digest = hashlib.sha256(workspace_bytes).hexdigest()
    envelope = json.loads(workspace_bytes)['candidate_envelope']
    speed = envelope['offline_screen_speed_rad_s']
    output = folder / f'trajectory-audit.{workspace_digest[:12]}.json'
    if output.exists():
        raise FileExistsError(output)
    prediction_bytes = (folder / 'offline-prediction.json').read_bytes()
    prediction = json.loads(prediction_bytes)
    observation_bytes = (folder / 'observation.json').read_bytes()
    hashes = {
        'observation_sha256': hashlib.sha256(observation_bytes).hexdigest(),
        'raw_sha256': hashlib.sha256((folder / 'raw.jpg').read_bytes()).hexdigest(),
    }
    if (any(prediction[key] != value for key, value in hashes.items())
            or prediction['urdf_joint_order'] != MODEL_ORDER or prediction['source_order'] != SOURCE_ORDER):
        raise ValueError('observation hashes or joint order do not match')
    limits = np.array(prediction['urdf_position_limits_rad'])
    observation = json.loads(observation_bytes)
    wire = np.array(observation['wire_state']['positions_rad'])
    if observation['wire_state_unit'] != 'rad':
        raise ValueError('expected radians')
    start = model_start(wire, limits)
    hz = prediction['source_nominal_hz']
    all_points = []
    cases = {}
    for name, diagnostic in prediction['diagnostics'].items():
        source, = np.array(diagnostic['dataset_scale_actions'])
        if source.shape != (50, 6) or not np.isfinite(source).all():
            raise ValueError('expected a finite 50-by-6 prediction')
        wire_j6 = source.copy()
        wire_j6[:, 5] = math.pi - wire_j6[:, 5]
        for interpretation, actions in [('identity', source), ('wire_j6', wire_j6)]:
            cases[f'{name}__{interpretation}'] = (
                actions, numeric_review(start, actions, limits, hz))
    # 单轴离线候选，仅筛查起点附近的 J5 正／负 1°，不生成控制指令。
    for sign in ((1, -1) if start[5] == 0. else ()):
        end = start.copy()
        end[4] += sign * math.radians(1)
        cases[f'j5_calibration_{sign:+d}deg'] = (end[None, :], {'target_model_rad': end.tolist()})

    indexes = {}
    for name, (actions, metrics) in cases.items():
        points, spans = sample_path(start, actions)
        indexes[name] = (len(all_points), len(points), spans, metrics)
        all_points.extend(points)
    samples = run_geometry(all_points)
    review = {}
    for name, (i, n, spans, metrics) in indexes.items():
        geometry = geometry_summary(samples[i:i + n], spans)
        poses = all_points[i:i + n]
        # 政策块依源名义时基筛查，校准候选仅以规划的 1 s 作离线筛查。
        dt = 1.0 if name.startswith('j5_calibration_') else 1.0 / hz
        checks = []
        for a, b in spans:
            segment = geometry['samples'][a:b + 1]
            reasons = set()
            if any(not v['tcp_inside'] or not v['height_inside'] for v in segment):
                reasons.add('WORKSPACE_BOUNDARY')
            if any(v['scene'] or v['strict_self'] for v in segment):
                reasons.add('COLLISION')
            if any(not v['in_bounds'] for v in segment):
                reasons.add('JOINT_LIMIT')
            if np.max(np.abs(np.subtract(poses[b], poses[a]))) / dt > speed:
                reasons.add('SPEED_LIMIT')
            # 每段独立收集诊断，保留现有门控的实际拒绝语义。
            guard = OfflineGuard(1.0, limits[:, 0], limits[:, 1], [speed] * 6)
            guard.observe(0., 0., connected=True)
            guarded = guard.check_segment(poses[a], poses[b], dt, 0., connected=True,
                                          collision_free=not reasons.intersection(
                                              {'WORKSPACE_BOUNDARY', 'COLLISION', 'JOINT_LIMIT'}))
            if bool(guarded) != bool(reasons):
                raise ValueError('offline gate and segment diagnostics disagree')
            checks.append(sorted(reasons))
        review[name] = dict(metrics=metrics, geometry=geometry,
                            timestep_s_for_screen=dt, decision='REJECT' if any(checks) else 'CANDIDATE_ONLY',
                            reject_counts=dict(Counter(reason for row in checks for reason in row)),
                            segment_reject_reasons=checks)

    report = dict(
        status='OFFLINE_ONLY_HYPOTHETICAL_MAPPING_NOT_APPROVED',
        prediction_sha256=hashlib.sha256(prediction_bytes).hexdigest(),
        workspace_sha256=workspace_digest,
        max_interpolation_step_rad=MAX_STEP_RAD, sampled_poses_total=len(samples),
        model_order=MODEL_ORDER, source_order=SOURCE_ORDER, assumed_model_start_rad=start.tolist(),
        nominal_source_hz=hz, hardware_dynamics_limits='UNVERIFIED',
        candidate_envelope=envelope,
        host_delta_ms=observation['host_read_delta_ns'] / 1e6,
        scene_review=review,
        actuator_commands=0,
    )
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observation', type=Path)
    args = parser.parse_args()
    folder = args.observation.resolve()
    if folder.parent != OBS_ROOT:
        parser.error('use a V1 observation directory on F:')
    audit(folder)


if __name__ == '__main__':
    main()
