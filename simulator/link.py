"""
UDP link between the simulator and Yamcs.

TM: one packet per UDP datagram, sent to Yamcs (link "udp-in", port 10015).
TC: Yamcs sends one packet per datagram to us (link "udp-out", port 10025).

`up` simulates the radio link: when False (no ground station pass), TM is
dropped and TCs are thrown away, just like a real spacecraft out of contact.
main.py sets it every tick from the orbit model (station elevation above 10 deg).
"""
from __future__ import annotations

import socket


class UdpLink:
    def __init__(self, tm_host: str, tm_port: int, tc_host: str, tc_port: int):
        self.tm_addr = (tm_host, tm_port)
        self.tm_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        self.tc_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.tc_socket.bind((tc_host, tc_port))
        self.tc_socket.setblocking(False)   # poll() must never stop the simulation clock

        self.up = True
        self.tm_sent = 0
        self.tm_dropped = 0
        self.tc_received = 0
        self.tc_dropped = 0

    def send(self, packet: bytes) -> None:
        """Send one TM packet, or drop it if the link is down."""
        if not self.up:
            self.tm_dropped += 1
            return
        self.tm_socket.sendto(packet, self.tm_addr)
        self.tm_sent += 1

    def poll(self) -> list[bytes]:
        """Return every TC that arrived since the last call (possibly none)."""
        received = []
        while True:
            try:
                data, _ = self.tc_socket.recvfrom(65535)
            except (BlockingIOError, ConnectionResetError):
                # ConnectionResetError: Windows reports an earlier "port unreachable" this way
                break
            if self.up:
                received.append(data)
                self.tc_received += 1
            else:
                self.tc_dropped += 1
        return received

    def close(self) -> None:
        self.tm_socket.close()
        self.tc_socket.close()
