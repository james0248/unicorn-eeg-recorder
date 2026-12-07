"""Record unfiltered Unicorn Hybrid Black samples from a Bluetooth serial port."""
import argparse
import csv
from datetime import datetime
import math
import re
from pathlib import Path
import struct
import sys
import time

import serial
from serial.tools import list_ports

START = bytes.fromhex("61 7c 87")
STOP = bytes.fromhex("63 5c c5")
UV_PER_COUNT = 4_500_000 / (6 * (2**23 - 1))
HEADER = ["host_unix_ns", "counter", "counter_break",
          *[f"eeg{i}_counts" for i in range(1, 9)],
          *[f"eeg{i}_uV" for i in range(1, 9)],
          "acc_x_raw", "acc_y_raw", "acc_z_raw",
          "gyro_x_raw", "gyro_y_raw", "gyro_z_raw", "status_raw"]


def frames(buffer):
    # Keep incomplete frames across reads. A payload can contain the header.
    while len(buffer) >= 45:
        if buffer[:2] != b"\xc0\x00" or buffer[43:45] != b"\r\n":
            del buffer[0]
            continue
        yield bytes(buffer[:45])
        del buffer[:45]


def decode(frame):
    eeg = [int.from_bytes(frame[i:i+3], "big", signed=True) for i in range(3, 27, 3)]
    *motion, counter = struct.unpack_from("<6hI", frame, 27)
    return counter, [*eeg, *(v * UV_PER_COUNT for v in eeg), *motion, frame[2]]


def record(port, path, seconds):
    previous = None
    count = breaks = 0
    buffer = bytearray()
    path.parent.mkdir(parents=True, exist_ok=True)
    with serial.Serial(port, 115200, timeout=5, write_timeout=2) as device:
        device.reset_input_buffer()
        try:
            device.write(START)
            if device.read(3) != bytes(3):
                raise RuntimeError("No valid start response. Check the headset and port.")
            device.timeout = 0.1
            with path.open("x", newline="", encoding="utf-8") as output:
                writer = csv.writer(output)
                writer.writerow(HEADER)
                print(f"Recording to {path.resolve()}\nPress Ctrl+C to stop.", flush=True)
                last = report = time.monotonic()
                end = None
                try:
                    while end is None or time.monotonic() < end:
                        buffer.extend(device.read(45))
                        received = time.time_ns()
                        now = time.monotonic()
                        for frame in frames(buffer):
                            if not count and seconds is not None:
                                end = now + seconds
                            counter, values = decode(frame)
                            gap = previous is not None and counter != (previous + 1) % 2**32
                            writer.writerow([received, counter, int(gap), *values])
                            previous = counter
                            breaks += int(gap)
                            count += 1
                            last = now
                        if now - last >= 5:
                            raise RuntimeError("No valid samples for 5 seconds. Check Bluetooth.")
                        if now - report >= 1:
                            output.flush()
                            print(f"\r{count} samples, {breaks} counter breaks", end="", flush=True)
                            report = now
                except KeyboardInterrupt:
                    pass
                finally:
                    print(f"\n{count} samples, {breaks} counter breaks.")
        finally:
            try:
                device.write(STOP)
            except OSError as error:
                print(f"Could not stop the headset. {error}", file=sys.stderr)


def bluetooth_name(address):
    if sys.platform != "win32":
        return ""
    import winreg
    key = r"SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Devices"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key + "\\" + address) as device:
            name = winreg.QueryValueEx(device, "Name")[0]
        if isinstance(name, bytes):
            name = name.decode("utf-8", errors="replace")
        return str(name).rstrip("\0")
    except OSError:
        return ""


def port_label(port):
    details = [port.device, port.description]
    # Windows often gives every Bluetooth serial port the same description.
    if port.hwid.upper().startswith("BTHENUM"):
        match = re.search(r"&([0-9a-f]{12})(?:_|$)", port.hwid, re.I)
        if match:
            address = match[1]
            if address == "000000000000":
                details.append("Incoming Bluetooth port")
            else:
                details.extend([bluetooth_name(address), "Outgoing Bluetooth port", address])
        else:
            details.append("Bluetooth")
    return " | ".join(part for part in details if part and part != "n/a")


def choose_port(list_only=False):
    ports = sorted(list_ports.comports())
    if not ports:
        message = "No serial ports found. Pair the headset in Bluetooth settings and try again."
        if list_only:
            print(message)
            return
        raise RuntimeError(message)
    print("Available serial ports")
    for number, port in enumerate(ports, 1):
        print(f"  {number}. {port_label(port)}")
    if list_only:
        return
    print("Select the outgoing Bluetooth port for your Unicorn headset.")
    while True:
        choice = input(f"Enter a number from 1 to {len(ports)}, or Q to quit: ").strip()
        if choice.lower() == "q":
            return
        if choice.isdecimal() and len(choice) <= 9 and 1 <= int(choice) <= len(ports):
            return ports[int(choice) - 1].device
        print("Invalid selection. Try again.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="Show serial ports and exit.")
    parser.add_argument("--port", help="Bluetooth serial port, such as COM5 or /dev/cu.UN-1234")
    parser.add_argument("--seconds", type=float, help="Record for this time after the first sample.")
    parser.add_argument("--output", type=Path, help="New CSV file. Default folder is ~/UnicornEEG.")
    args = parser.parse_args()
    if args.seconds is not None and not (math.isfinite(args.seconds) and args.seconds > 0):
        parser.error("Use a positive, finite duration.")
    if args.list:
        choose_port(list_only=True)
        return
    port = args.port or choose_port()
    if not port:
        return
    path = args.output or Path.home() / "UnicornEEG" / datetime.now().strftime("EEG-%Y%m%d-%H%M%S-%f.csv")
    print(f"Opening {port}", flush=True)
    record(port, path, args.seconds)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, EOFError) as error:
        sys.exit(f"Recording failed. {error}")
    except KeyboardInterrupt:
        sys.exit(130)
