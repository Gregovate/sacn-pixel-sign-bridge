"""Matrix regressions and a loopback MQTT publisher → bridge → E1.31 listener."""

import json
import logging
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import paho.mqtt.client as mqtt
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sign_bridge"))
from bridge import Overlay, run
from matrix import Matrix, render


def options(**changes):
    defaults = yaml.safe_load((ROOT / "sign_bridge/config.yaml").read_text())["options"]
    return defaults | {"controller_ip": "127.0.0.1"} | changes


class MatrixTests(unittest.TestCase):
    def test_serpentine_and_progressive_corners(self):
        for layout in ("serpentine", "progressive"):
            for corner in ("top_left", "top_right", "bottom_left", "bottom_right"):
                matrix = Matrix.from_options(options(width=4, height=3, start_corner=corner, layout=layout))
                x = 0 if corner.endswith("left") else 3
                y = 0 if corner.startswith("top") else 2
                self.assertEqual(matrix.wire_index(x, y), 0)
                next_x = 3 - x if layout == "serpentine" else x
                self.assertEqual(matrix.wire_index(next_x, 1), 4)
                self.assertEqual(sorted(matrix.wire_index(a, b) for a in range(4) for b in range(3)),
                                 list(range(12)))

    def test_msb_split_map_and_universes(self):
        matrix = Matrix.from_options(options(layout="msb_split_80x34", color_order="GRB"))
        positions = [(79, 33), (0, 33), (0, 32), (79, 17), (79, 16), (0, 0)]
        self.assertEqual([matrix.wire_index(*p) for p in positions], [0, 79, 80, 1280, 1360, 2719])
        self.assertEqual(len({matrix.wire_index(x, y) for x in range(80) for y in range(34)}), 2720)
        frames = matrix.frames(Image.new("RGB", (80, 34), (1, 2, 3)))
        self.assertEqual(len(frames), 16)
        self.assertTrue(all(frame == (2, 1, 3) * 170 for frame in frames))

    def test_channel_order_and_partial_universe(self):
        matrix = Matrix.from_options(options(width=3, height=2, pixels_per_universe=4, color_order="BGR"))
        frames = matrix.frames(Image.new("RGB", (3, 2), (10, 20, 30)))
        self.assertEqual(frames, [(30, 20, 10) * 4, (30, 20, 10) * 2])

    def test_text_in_both_lines(self):
        matrix = Matrix.from_options(options())
        image = render(matrix, {"command": "show", "lines": ["HELLO", "WORLD"], "color": "#00FF00"})
        for top in (0, 17):
            self.assertIsNotNone(image.crop((0, top, 80, top + 17)).getbbox())
        self.assertEqual(image.getextrema()[1][1], 255)

    def test_invalid_configuration(self):
        for change in ({"controller_ip": ""}, {"controller_ip": "239.0.0.1"}, {"priority": 201},
                       {"first_universe": 63999}, {"layout": "msb_split_80x34", "width": 20}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                Overlay(options(**change))

    def test_invalid_message_leaves_sender_idle(self):
        overlay = Overlay(options())
        for bad in ([], {"command": "bad"}, {"command": "show", "lines": [""]},
                    {"command": "test", "seconds": True}, {"command": "test", "seconds": 301},
                    {"command": "show", "lines": ["A"], "color": "no"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                overlay.command(json.dumps(bad).encode())
            self.assertIsNone(overlay.sender)


class Listening(logging.Handler):
    def __init__(self):
        super().__init__()
        self.ready = threading.Event()

    def emit(self, record):
        if record.getMessage().startswith("Listening on "):
            self.ready.set()


class NetworkTests(unittest.TestCase):
    def test_mqtt_to_wire(self):
        # All network traffic in this test stays on loopback. Decode actual
        # E1.31 header offsets rather than mocking the transport or sender.
        with tempfile.TemporaryDirectory() as directory:
            with socket.socket() as free:
                free.bind(("127.0.0.1", 0))
                port = free.getsockname()[1]
            config = Path(directory) / "broker.yaml"
            config.write_text(yaml.safe_dump({
                "listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{port}"}},
                "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}},
            }))
            binary = shutil.which("amqtt") or str(Path(sys.executable).with_name("amqtt"))
            with subprocess.Popen([binary, "-c", str(config)], stdout=subprocess.DEVNULL) as broker:
                try:
                    self.exercise_broker(port, broker)
                finally:
                    if broker.poll() is None:
                        broker.terminate()

    def exercise_broker(self, port, broker):
        topic = "testing/pixel/command"
        publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        for _ in range(100):
            try:
                publisher.connect("127.0.0.1", port)
                break
            except ConnectionRefusedError:
                if broker.poll() is not None:
                    self.fail("Loopback MQTT broker exited before accepting connections")
                time.sleep(0.05)
        else:
            self.fail("Loopback MQTT broker did not start")
        publisher.loop_start()
        self.addCleanup(publisher.loop_stop)
        self.addCleanup(publisher.disconnect)

        def send(command, retain=False):
            info = publisher.publish(topic, json.dumps(command), qos=1, retain=retain)
            info.wait_for_publish(timeout=3)
            self.assertTrue(info.is_published())

        send({"command": "test", "seconds": 30}, retain=True)
        ready = Listening()
        logger = logging.getLogger("pixel_sign")
        old_level = logger.level
        logger.setLevel(logging.INFO)
        logger.addHandler(ready)
        self.addCleanup(logger.setLevel, old_level)
        self.addCleanup(logger.removeHandler, ready)

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver:
            receiver.bind(("127.0.0.1", 5568))
            settings = options(mqtt_host="127.0.0.1", mqtt_port=port, mqtt_topic=topic,
                               width=4, height=4, first_universe=21, pixels_per_universe=8)
            stop = threading.Event()
            worker = threading.Thread(target=run, args=(settings, stop), daemon=True)
            worker.start()
            try:
                self.assertTrue(ready.ready.wait(6), "bridge did not subscribe")
                receiver.settimeout(0.45)
                with self.assertRaises(socket.timeout, msg="retained command was replayed"):
                    receiver.recv(1024)

                def collect(terminated, timeout=3):
                    packets = {}
                    end = time.monotonic() + timeout
                    while len(packets) < 2:
                        remaining = end - time.monotonic()
                        self.assertGreater(remaining, 0)
                        receiver.settimeout(remaining)
                        packet = receiver.recv(1024)
                        self.assertEqual(packet[4:16], b"ASC-E1.17\x00\x00\x00")
                        if bool(packet[112] & 0x40) == terminated:
                            packets[int.from_bytes(packet[113:115], "big")] = packet
                    self.assertEqual(set(packets), {21, 22})
                    return packets

                send({"command": "test", "seconds": 1})
                packets = collect(False)
                self.assertEqual(packets[21][108], 150)
                self.assertEqual(packets[21][126:129], bytes((255, 0, 0)))
                self.assertEqual(packets[21][135:138], bytes((0, 255, 0)))
                collect(True)

                # A long overlay should return both universes immediately on release.
                send({"command": "show", "lines": ["I"], "seconds": 60})
                collect(False)
                send({"command": "release"})
                collect(True)

                send({"command": "test", "seconds": 60})
                collect(False)
                broker.terminate()
                collect(True, timeout=5)
            finally:
                stop.set()
                worker.join(6)
                self.assertFalse(worker.is_alive())
