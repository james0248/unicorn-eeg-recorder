import unittest
from unittest.mock import patch

from serial.tools.list_ports_common import ListPortInfo
import record


def port(number, address):
    item = ListPortInfo(f"COM{number}")
    item.description = "Standard Serial over Bluetooth link"
    item.hwid = "BTHENUM\\service\\7&abc&0&" + address + "_C00000000"
    return item


incoming = port(4, "000000000000")
outgoing = port(12, "ABCDEF123456")


class MenuTest(unittest.TestCase):
    @patch.object(record.list_ports, "comports", return_value=[outgoing, incoming])
    @patch.object(record, "bluetooth_name", return_value="UN-1234")
    @patch("builtins.input", side_effect=["abc", "0", "3", "2"])
    def test_select(self, prompt, name, ports):
        self.assertIn("Incoming", record.port_label(incoming))
        self.assertIn("UN-1234", record.port_label(outgoing))
        self.assertEqual(record.choose_port(), "COM12")
        name.assert_called_with("ABCDEF123456")

    @patch.object(record.list_ports, "comports", return_value=[outgoing])
    @patch("builtins.input", return_value="q")
    def test_single_port_still_prompts(self, prompt, ports):
        self.assertIsNone(record.choose_port())
        prompt.assert_called_once()

    @patch.object(record.list_ports, "comports", return_value=[])
    def test_no_ports(self, ports):
        with self.assertRaisesRegex(RuntimeError, "Pair"):
            record.choose_port()


if __name__ == "__main__":
    unittest.main()
