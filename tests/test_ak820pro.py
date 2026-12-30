"""EN: Tests with a fake keyboard: the real one is never touched.
RU: Тесты с поддельной клавиатурой: настоящая не трогается.
"""
import contextlib
import io
import os
import sys
import types
import unittest
from datetime import datetime
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ak820pro as ak  # noqa: E402


class FakeKeyboard:
    devices = [(0x8009, "fake")]
    refuse_open = refuse_write = refuse_read = False

    def __init__(self, path):
        if self.refuse_open:
            raise PermissionError(13, "Permission denied")
        self.closed = False
        type(self).last = self
        self.log = []

    @classmethod
    def find(cls):
        return cls.devices

    def write(self, packet):
        if self.refuse_write:
            raise OSError("write")
        self.log.append(packet)

    def read(self):
        if self.refuse_read:
            raise OSError("stall")
        return bytes(64)

    def close(self):
        self.closed = True


def call(*argv, **attrs):
    kind = type("Kind", (FakeKeyboard,), attrs)
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(ak, "backend", lambda: kind), mock.patch.object(ak.time, "sleep"), \
            mock.patch.dict(os.environ, {"AK820_LANG": attrs.get("lang", "en")}), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = ak.main(list(argv))
    return code, out.getvalue(), err.getvalue(), getattr(kind, "last", None)


class Packets(unittest.TestCase):
    def test_time(self):
        p = ak.time_packets(datetime(2026, 12, 30, 11, 19, 20))
        self.assertEqual([x[:9].hex() for x in p],
                         ["041800000000000001", "042800000000000001",
                          "00015a1a0c1e0b1314", "040200000000000000"])
        self.assertEqual(p[2][10], 4)
        self.assertEqual(p[2][62:], b"\xaa\x55")
        self.assertTrue(all(len(x) == 64 for x in p))

    def test_sleep_8009_same_value_in_both_places(self):
        for name, value in ak.SLEEP.items():
            p = ak.sleep_packets(0x8009, name)
            self.assertEqual(p[1][:9].hex(), "041701000000000001")
            self.assertEqual((p[2][6], p[2][8]), (value, value))

    def test_sleep_800a_keeps_response_apart(self):
        p = ak.sleep_packets(0x800A, "30", 5)[2]
        self.assertEqual(p[:9].hex(), "000100000001030005")
        self.assertEqual(p[62:], b"\xaa\x55")


class Commands(unittest.TestCase):
    def test_time_and_sleep_are_sent(self):
        for argv, command in ((["time"], 0x28), (["sleep", "30"], 0x17)):
            code, out, err, dev = call(*argv)
            self.assertEqual((code, err, len(dev.log), dev.log[1][1]), (0, "", 4, command))
            self.assertIn("Sent to the keyboard", out)
            self.assertTrue(dev.closed)

    def test_refused_read_is_fine(self):
        self.assertEqual(call("time", refuse_read=True)[0], 0)

    def test_list_and_dry_run_do_not_open(self):
        code, out, _, dev = call("list")
        self.assertEqual((code, dev), (0, None))
        self.assertIn("0c45:8009", out)
        code, out, _, dev = call("sleep", "5", "--dry-run", devices=[])
        self.assertEqual((code, dev, len(out.split())), (0, None, 4))

    def test_errors(self):
        for attrs, text in (({"devices": []}, "not found"),
                            ({"devices": [(0x8009, "a"), (0x8009, "b")]}, "More than one"),
                            ({"refuse_open": True}, "Cannot open"),
                            ({"refuse_write": True}, "did not accept")):
            code, _, err, _ = call("time", **attrs)
            self.assertEqual(code, 1)
            self.assertIn(text, err)

    def test_response_only_for_800a(self):
        code, _, err, dev = call("sleep", "30", "--response", "2")
        self.assertEqual((code, dev), (1, None))
        self.assertIn("800a", err)
        code, _, _, dev = call("sleep", "30", "--response", "2", devices=[(0x800A, "x")])
        self.assertEqual((code, dev.log[2][6], dev.log[2][8]), (0, 3, 2))

    def test_russian(self):
        self.assertIn("не найдена", call("time", devices=[], lang="ru")[2])

    def test_wrong_minutes(self):
        with self.assertRaises(SystemExit):
            call("sleep", "7")


class HidapiBackend(unittest.TestCase):
    def test_picks_the_settings_channel(self):
        def dev(pid, page, number, path):
            return {"product_id": pid, "usage_page": page, "interface_number": number, "path": path}
        listing = [dev(0x8009, 0x0001, 0, b"typing"), dev(0x8009, 0xFF68, 2, b"screen"),
                   dev(0x8009, 0xFF13, -1, b"settings"), dev(0xFDFD, 0xFF13, 3, b"receiver")]
        fake = types.SimpleNamespace(device=object, enumerate=lambda vid, pid: listing)
        with mock.patch.dict(sys.modules, {"hid": fake}):
            self.assertEqual(ak.Hidapi.find(), [(0x8009, b"settings")])
            listing[:] = [dev(0x800A, 0, 3, b"by number"), dev(0x800A, 0, 1, b"typing")]
            self.assertEqual(ak.Hidapi.find(), [(0x800A, b"by number")])

    def test_missing_package(self):
        with mock.patch.dict(sys.modules, {"hid": None}):
            with self.assertRaises(ak.Fail):
                ak.Hidapi.find()


if __name__ == "__main__":
    unittest.main()
