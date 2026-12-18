"""路线 C 的来源、单位和协议兼容回归。"""
from dataclasses import replace
from pathlib import Path
from time import time
from unittest import TestCase

from app.control import Action
from app.data import DatasetAdapter, DatasetRecorder
from app.observation import Frame, Observation
from app.policy import MockPolicy, PI0PolicyAdapter, PolicyUnavailable
from app.route_c import ObservationContext, absolute_joint_target, joint_names
from app.transport import MemoryLoopback, PolicyClient, PolicyService, TransportError


def sample(width=6):
    key = "observation.images.test"
    context = ObservationContext("SIMULATION_DATA", joint_names(width), "radian", {key: "sim"}, 100, "simulation")
    return Observation((0.,) * width, {key: Frame(1, 1, bytes(3))}, "test", time(), "one", 0, context)


class RouteCTest(TestCase):
    def test_sim_metadata_round_trips_and_mixed_width_is_rejected(self):
        for width in (6, 12):
            with self.subTest(width=width):
                stored = []

                class Recorder(MockPolicy):
                    def predict(self, obs):
                        stored.append(obs.context)
                        return super().predict(obs)

                service = PolicyService(lambda: Recorder(width), width)
                client = PolicyClient(0, width, loopback=MemoryLoopback(service))
                client.reset("one")
                obs = sample(width)
                self.assertEqual(len(client.predict_chunk(obs).actions[0].values), width)
                self.assertEqual(stored[0].source, "SIMULATION_DATA")
                self.assertEqual(tuple(stored[0].joints), joint_names(width))
                with self.assertRaises(TransportError):
                    client.predict_chunk(obs)
                with self.assertRaises(ValueError):
                    client.predict_chunk(sample(18-width))
                with self.assertRaises(ValueError):
                    replace(obs, context=replace(obs.context, clock="monotonic")).validate(width)

    def test_joint_unit_mode_and_finiteness(self):
        import math

        for width in (6, 12):
            names = joint_names(width)
            present = (1.,) * width
            target = absolute_joint_target([9.] * width, present, names, "degree", "delta_joint", backend_unit="radian")
            self.assertAlmostEqual(target[-1], 1 + math.radians(9))
            degree = absolute_joint_target([math.pi] * width, present, names, "radian", "absolute_joint", backend_unit="degree")
            self.assertAlmostEqual(degree[0], 180.)
            for bad in (float("nan"), float("inf")):
                with self.assertRaises(ValueError):
                    absolute_joint_target([bad] * width, present, names, "degree", "absolute_joint", backend_unit="radian")
            with self.assertRaises(ValueError):
                absolute_joint_target([0.] * width, present, names[::-1], "degree", "absolute_joint", backend_unit="radian")

    def test_sim_cannot_enter_pi0_or_formal_recording(self):
        obs = sample()
        policy = PI0PolicyAdapter(Path("."), None, 6)
        policy.reset(obs.session)
        with self.assertRaisesRegex(PolicyUnavailable, "REAL_DATA"):
            policy.predict(obs)
        recorder = DatasetRecorder(6)
        recorder.append(obs, Action(obs.state, "teleop", "degree", "absolute_joint", obs.session, obs.seq, obs.timestamp, 1.))
        with self.assertRaisesRegex(ValueError, "非真实观测"):
            DatasetAdapter(None, 6).write_episode(recorder)

    def test_formal_wire_gate_requires_marked_real_degree_context(self):
        service = PolicyService(lambda: MockPolicy(6), 6, require_real=True)
        client = PolicyClient(0, 6, loopback=MemoryLoopback(service))
        client.reset("one")
        observation = sample()
        for context in (None, observation.context):
            with self.assertRaisesRegex(TransportError, "REAL_DATA"):
                client.predict(replace(observation, context=context))
        real = replace(observation.context, source="REAL_DATA", clock="monotonic", unit="degree")
        self.assertEqual(len(client.predict(replace(observation, context=real)).values), 6)
