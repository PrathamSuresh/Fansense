"""Paced unicast packets routed from the laptop to the CSI receiver.

The associated router remains the over-air transmitter measured by the ESP32.
No Internet access or router administrator login is required.
"""

import argparse
import ipaddress
import socket
import struct
import threading
import time


class CSITraffic:
    def __init__(self, host, port=5555, rate=100):
        address = ipaddress.ip_address(host)
        if address.version != 4 or not address.is_private or address.is_loopback:
            raise ValueError("Use the receiver's private LAN IPv4 address")
        if not 1 <= rate <= 200 or not 1 <= port <= 65535:
            raise ValueError("rate must be 1..200 Hz and port must be 1..65535")
        self.target = (str(address), port)
        self.rate = rate
        self.sent = 0
        self.error = None
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)

    def start(self):
        self.thread.start()
        return self

    def run(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as stream:
                deadline = time.perf_counter()
                while not self.stop_event.is_set():
                    payload = struct.pack("!8sIQ", b"FANSENSE", self.sent % 2**32,
                                          time.monotonic_ns()) + bytes(236)
                    stream.sendto(payload, self.target)
                    self.sent += 1
                    deadline += 1 / self.rate
                    remaining = deadline - time.perf_counter()
                    if remaining < -1 / self.rate:
                        deadline = time.perf_counter()  # Avoid a large catch-up burst.
                        remaining = 0
                    self.stop_event.wait(max(0, remaining))
        except OSError as exc:
            self.error = str(exc)

    def close(self):
        self.stop_event.set()
        self.thread.join(timeout=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--esp-ip", required=True)
    parser.add_argument("--port", type=int, default=5555)
    parser.add_argument("--rate", type=float, default=100)
    parser.add_argument("--seconds", type=float, default=60)
    args = parser.parse_args()
    if not 0 < args.seconds <= 3600:
        parser.error("seconds must be positive and at most 3600")
    traffic = CSITraffic(args.esp_ip, args.port, args.rate).start()
    print(f"Sending {args.rate:g} packets/s to {args.esp_ip}:{args.port}", flush=True)
    start = time.monotonic()
    try:
        while time.monotonic() - start < args.seconds and not traffic.error:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        traffic.close()
    if traffic.error:
        raise SystemExit(traffic.error)
    print(f"Sent {traffic.sent} packets in {time.monotonic() - start:.2f}s")


if __name__ == "__main__":
    main()
