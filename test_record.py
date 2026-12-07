"""Run the recorder against a simulated serial headset on macOS or Linux."""
import csv
import os
from pathlib import Path
import select
import struct
import subprocess
import sys
import tempfile
import unittest


class RecorderTest(unittest.TestCase):
    def test_stream(self):
        master, slave = os.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        command = [os.environ["RECORDER"]] if "RECORDER" in os.environ else [sys.executable, "record.py"]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            with subprocess.Popen(command + ["--port", os.ttyname(slave), "--seconds", "0.3",
                                             "--output", str(path)]) as process:
                try:
                    self.assertTrue(select.select([master], [], [], 10)[0])
                    self.assertEqual(os.read(master, 3), bytes.fromhex("61 7c 87"))
                    os.write(master, bytes(3) + b"noise")
                    for n in (4294967295, 0, 2):
                        frame = (bytes.fromhex("c0 00 8f 80 00 00 7f ff ff ff ff ff")
                                 + bytes(15) + struct.pack("<6hI", -3, 2, 1, 4, 5, 6, n) + b"\r\n")
                        os.write(master, frame[:13])
                        os.write(master, frame[13:])
                    self.assertEqual(process.wait(timeout=10), 0)
                    self.assertTrue(select.select([master], [], [], 1)[0])
                    self.assertEqual(os.read(master, 3), bytes.fromhex("63 5c c5"))
                finally:
                    if process.poll() is None:
                        process.kill()
            with path.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["counter_break"] for r in rows], ["0", "0", "1"])
            self.assertEqual(rows[0]["eeg1_counts"], "-8388608")
            self.assertEqual(float(rows[0]["eeg2_uV"]), 750000)
            self.assertEqual(rows[0]["eeg3_counts"], "-1")
            self.assertEqual(rows[0]["acc_x_raw"], "-3")
            self.assertEqual(rows[0]["status_raw"], "143")


if __name__ == "__main__":
    unittest.main()
