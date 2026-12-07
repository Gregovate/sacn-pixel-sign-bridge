"""Send time-limited MQTT overlays to a single unicast E1.31 controller."""

import json
import logging
import signal
import threading
import time
import uuid
from ipaddress import IPv4Address
from pathlib import Path

import paho.mqtt.client as mqtt
import sacn

from matrix import Matrix, render

LOG = logging.getLogger("pixel_sign")


class Overlay:
    def __init__(self, options):
        self.matrix = Matrix.from_options(options)
        if not options.get("controller_ip"):
            raise ValueError("Set controller_ip to the pixel controller's lighting-network IPv4 address.")
        address = IPv4Address(options["controller_ip"])
        if address.is_multicast or address.is_unspecified or str(address) == "255.255.255.255":
            raise ValueError("controller_ip must be a unicast IPv4 address.")
        self.destination = str(address)
        self.bind = str(IPv4Address(options["bind_ip"]))
        name = options["sign_name"].strip()
        # The sACN source-name field allows 63 bytes plus its terminating NUL.
        if not name.isascii() or not name.isprintable() or not 1 <= len(name) <= 63:
            raise ValueError("Use 1 to 63 printable ASCII characters for sign_name.")
        self.name = name
        self.cid = tuple(uuid.uuid4().bytes)
        self.first = options["first_universe"]
        self.priority = options["priority"]
        if not 0 <= self.priority <= 200:
            raise ValueError("priority must be in the range 0 to 200.")
        last = self.first + self.matrix.universes - 1
        if self.first < 1 or last > 63999 or self.matrix.universes > 64:
            raise ValueError("Use up to 64 consecutive universes in the range 1 to 63999.")
        self.sender = None
        self.deadline = 0.0

    def release(self, reason):
        if self.sender is None:
            return
        try:
            for universe in range(self.first, self.first + self.matrix.universes):
                try:
                    # deactivate_output sends the E1.31 stream-terminated packets.
                    self.sender.deactivate_output(universe)
                except OSError as exc:
                    LOG.warning("Could not announce release on universe %s: %s", universe, exc)
        finally:
            self.sender.stop()
            self.sender = None
            self.deadline = 0.0
        LOG.info("Released sign (%s)", reason)

    def expire(self):
        if self.sender is not None and time.monotonic() >= self.deadline:
            self.release("timer expired")

    def command(self, payload):
        if len(payload) > 2048:
            raise ValueError("Command exceeds 2048 bytes.")
        data = json.loads(payload)
        if not isinstance(data, dict) or data.get("command") not in ("show", "test", "release"):
            raise ValueError("Expected a JSON object with command show, test or release.")
        if data["command"] == "release":
            self.release("requested")
            return
        seconds = data.get("seconds", 10)
        if type(seconds) is not int or not 1 <= seconds <= 300:
            raise ValueError("seconds must be a whole number from 1 to 300.")
        frames = self.matrix.frames(render(self.matrix, data))
        new_sender = self.sender is None
        if new_sender:
            self.sender = sacn.sACNsender(bind_address=self.bind, bind_port=0,
                                          source_name=self.name, cid=self.cid, universeDiscovery=False)
        try:
            for universe, frame in enumerate(frames, self.first):
                if new_sender:
                    self.sender.activate_output(universe)
                    output = self.sender[universe]
                    output.destination = self.destination
                    output.multicast = False
                    output.priority = self.priority
                self.sender[universe].dmx_data = frame
            if new_sender:
                self.sender.start()
            self.deadline = time.monotonic() + seconds
            LOG.info("Displaying %s for %s seconds", data["command"], seconds)
        except Exception:
            self.release("output error")
            raise


def run(options, stop):
    overlay = Overlay(options)
    topic = options["mqtt_topic"]
    if not topic or any(char in topic for char in ("+", "#", "\x00")):
        raise ValueError("mqtt_topic must be one exact MQTT topic.")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, clean_session=True)
    if options.get("mqtt_username"):
        client.username_pw_set(options["mqtt_username"], options.get("mqtt_password"))

    def connected(client, userdata, flags, reason, properties):
        if reason.is_failure:
            LOG.error("MQTT connection refused: %s", reason)
            return
        client.subscribe(topic, qos=0)

    def subscribed(client, userdata, mid, reasons, properties):
        if any(code.is_failure for code in reasons):
            LOG.error("MQTT broker denied subscription to %s. Check the account permissions.", topic)
        else:
            LOG.info("Listening on %s", topic)

    def received(client, userdata, message):
        # Ignore commands replayed by the broker when subscribing after a restart.
        if message.retain:
            return
        try:
            overlay.command(message.payload)
        except (ValueError, OSError, RecursionError) as exc:
            LOG.warning("Command failed: %s", exc)
            overlay.release("invalid command or output error")

    client.on_connect = connected
    client.on_subscribe = subscribed
    client.on_message = received
    while not stop.is_set():
        try:
            client.connect(options["mqtt_host"], options["mqtt_port"], keepalive=15)
            # One loop owns rendering, network callbacks and the release timer.
            # The timer still runs when the broker is silent.
            while not stop.is_set():
                result = client.loop(timeout=0.2)
                overlay.expire()
                if result != mqtt.MQTT_ERR_SUCCESS:
                    LOG.warning("MQTT connection ended: %s", mqtt.error_string(result))
                    break
        except OSError as exc:
            LOG.warning("MQTT connection error: %s", exc)
        finally:
            overlay.release("bridge stopped or MQTT disconnected")
            client.disconnect()
        stop.wait(3)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    stop = threading.Event()
    for event in (signal.SIGTERM, signal.SIGINT):
        signal.signal(event, lambda *_: stop.set())
    try:
        run(json.loads(Path("/data/options.json").read_text(encoding="utf-8")), stop)
    except (ValueError, KeyError, OSError) as exc:
        raise SystemExit(f"Cannot start bridge: {exc}") from exc


if __name__ == "__main__":
    main()
