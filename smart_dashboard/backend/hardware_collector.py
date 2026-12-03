"""Collect local hardware metrics without a Raspberry Pi-specific dependency."""

import socket
import time
from pathlib import Path

import psutil


def read_sensor(path, divisor):
    try:
        return int(Path(path).read_text().strip()) / divisor
    except (OSError, ValueError):
        return None


class HardwareCollector:
    def __init__(self):
        self.last_net_time = time.monotonic()
        self.last_net_io = psutil.net_io_counters()
        try:
            self.model = Path("/proc/device-tree/model").read_text().rstrip("\0\n")
        except OSError:
            self.model = "Local system"

    def _get_network_speed(self):
        current_time = time.monotonic()
        current_io = psutil.net_io_counters()
        elapsed = current_time - self.last_net_time
        previous_io = self.last_net_io
        self.last_net_time, self.last_net_io = current_time, current_io

        if elapsed <= 0 or current_io is None or previous_io is None:
            return 0.0, 0.0
        tx = max(0, current_io.bytes_sent - previous_io.bytes_sent) / elapsed / 1024
        rx = max(0, current_io.bytes_recv - previous_io.bytes_recv) / elapsed / 1024
        return round(tx, 2), round(rx, 2)

    def get_ip_address(self):
        try:
            # UDP connect selects a local route without sending a datagram.
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
                connection.connect(("8.8.8.8", 1))
                return connection.getsockname()[0]
        except OSError:
            return "127.0.0.1"

    def fetch_system_stats(self):
        tx_kbps, rx_kbps = self._get_network_speed()
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        temperature = read_sensor("/sys/class/thermal/thermal_zone0/temp", 1000)
        frequency = read_sensor(
            "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", 1000
        )
        if frequency is None:
            cpu_frequency = psutil.cpu_freq()
            frequency = cpu_frequency.current if cpu_frequency else None

        return {
            "model": self.model,
            "cpu_usage_percent": psutil.cpu_percent(interval=0.1),
            "cpu_temp_c": round(temperature, 1) if temperature is not None else None,
            "cpu_freq_mhz": round(frequency) if frequency is not None else None,
            "mem_usage_percent": memory.percent,
            "mem_used_gb": round(memory.used / 1024**3, 2),
            "mem_total_gb": round(memory.total / 1024**3, 2),
            "disk_used_gb": round(disk.used / 1024**3, 1),
            "disk_total_gb": round(disk.total / 1024**3, 1),
            "ip_address": self.get_ip_address(),
            "net_tx_kbps": tx_kbps,
            "net_rx_kbps": rx_kbps,
        }
