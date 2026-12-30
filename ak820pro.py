#!/usr/bin/env python3
"""EN: Clock and sleep timer of the Ajazz / Epomaker AK820 Pro keyboard, over the USB cable.

    ak820pro.py time              set the clock on the screen to the time of this computer
    ak820pro.py sleep 30          sleep timer: never, 1, 5 or 30 minutes
    ak820pro.py list              show the keyboard, change nothing

  Linux needs only Python. Windows and macOS also need: pip install hidapi
RU: Часы и таймер сна клавиатуры Ajazz / Epomaker AK820 Pro через кабель USB.

    ak820pro.py time              поставить часы на экране по времени этого компьютера
    ak820pro.py sleep 30          таймер сна: never (никогда), 1, 5 или 30 минут
    ak820pro.py list              показать клавиатуру, ничего не менять

  В Linux нужен только Python. В Windows и macOS нужен ещё пакет: pip install hidapi
"""
import argparse
import glob
import locale
import os
import sys
import time
from datetime import datetime

VERSION = "0.1.0"
VID = 0x0C45
MODELS = {0x8009: "AK820 Pro", 0x800A: "AK820 Pro (v1.1)"}
# EN: vendor channel for settings; typing goes through other interfaces
# RU: канал производителя для настроек; набор текста идёт через другие интерфейсы
USAGE_PAGE = 0xFF13
# EN: the same channel by number, if the system does not tell the usage page
# RU: тот же канал по номеру, если система не сообщает usage page
INTERFACE = 3
SIZE = 64
SLEEP = {"never": 0, "1": 1, "5": 2, "30": 3}


class Fail(Exception):
    pass


def russian():
    lang = os.environ.get("AK820_LANG") or locale.getlocale()[0] or ""
    return lang.lower().startswith("ru")


def tr(en, ru):
    return ru if russian() else en


# --- packets · пакеты ---

def control(command, b8, b2=0):
    p = bytearray(SIZE)
    p[0], p[1], p[2], p[8] = 0x04, command, b2, b8
    return bytes(p)


def data(values):
    p = bytearray(SIZE)
    for index, value in values.items():
        p[index] = value
    p[62], p[63] = 0xAA, 0x55
    return bytes(p)


START = control(0x18, 1)
SAVE = control(0x02, 0)


def time_packets(t):
    return [START, control(0x28, 1),
            data({1: 0x01, 2: 0x5A, 3: t.year - 2000, 4: t.month, 5: t.day,
                  6: t.hour, 7: t.minute, 8: t.second, 10: 0x04}),
            SAVE]


def sleep_packets(pid, name, response=3):
    value = SLEEP[name]
    # EN: 800a: byte 6 is the sleep timer, byte 8 is the key response level.
    #   8009: the timer is known to be byte 8. Byte 6 gets the same value, so the timer
    #   is right even if this firmware uses the newer layout.
    # RU: 800a: байт 6 это таймер сна, байт 8 это уровень отклика клавиш.
    #   8009: известно, что таймер в байте 8. Байт 6 получает то же значение, поэтому таймер
    #   верный, даже если в этой прошивке раскладка новее.
    b8 = value if pid == 0x8009 else response
    return [START, control(0x17, 1, 1), data({1: 1, 5: 1, 6: value, 8: b8}), SAVE]


# --- access to the keyboard · доступ к клавиатуре ---

class LinuxHidraw:
    """EN: /dev/hidraw*, standard library only.
    RU: /dev/hidraw*, только стандартная библиотека.
    """

    @staticmethod
    def find():
        found = []
        for path in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
            try:
                with open(path + "/device/uevent") as f:
                    env = dict(x.split("=", 1) for x in f.read().splitlines() if "=" in x)
                bus, vid, pid = (int(x, 16) for x in env["HID_ID"].split(":"))
                with open(path + "/device/report_descriptor", "rb") as f:
                    head = f.read(3)
            except (OSError, KeyError, ValueError):
                continue
            page = head[1] | head[2] << 8 if len(head) == 3 and head[0] == 0x06 else 0
            if bus == 3 and vid == VID and pid in MODELS and page == USAGE_PAGE:
                found.append((pid, "/dev/" + os.path.basename(path)))
        return found

    def __init__(self, path):
        self.fd = os.open(path, os.O_RDWR)

    @staticmethod
    def _request(number, size):
        return 3 << 30 | size << 16 | ord("H") << 8 | number

    def write(self, packet):
        import fcntl
        # EN: the first byte is the report number, 0 here
        # RU: первый байт это номер отчёта, здесь 0
        buf = bytearray(b"\0" + packet)
        fcntl.ioctl(self.fd, self._request(0x06, len(buf)), buf)

    def read(self):
        import fcntl
        buf = bytearray(SIZE + 1)
        fcntl.ioctl(self.fd, self._request(0x07, len(buf)), buf)
        return bytes(buf[1:])

    def close(self):
        os.close(self.fd)


class Hidapi:
    """EN: Windows and macOS: the hidapi package.
    RU: Windows и macOS: пакет hidapi.
    """

    @staticmethod
    def _module():
        try:
            import hid
        except ImportError:
            hid = None
        if not hasattr(hid, "device"):  # another package is also called "hid" · другой пакет тоже называется "hid"
            raise Fail(tr("The hidapi package is missing. Install it: python -m pip install hidapi",
                          "Нет пакета hidapi. Установите: python -m pip install hidapi"))
        return hid

    @classmethod
    def find(cls):
        found = []
        for d in cls._module().enumerate(VID, 0):
            page = d.get("usage_page") or 0
            ours = page == USAGE_PAGE or (page == 0 and d.get("interface_number") == INTERFACE)
            if d["product_id"] in MODELS and ours:
                found.append((d["product_id"], d["path"]))
        return found

    def __init__(self, path):
        self.dev = self._module().device()
        self.dev.open_path(path)

    def write(self, packet):
        if self.dev.send_feature_report(b"\0" + packet) < 0:
            raise OSError(self.dev.error() or "send_feature_report")

    def read(self):
        reply = bytes(self.dev.get_feature_report(0, SIZE + 1))
        if not reply:
            raise OSError("get_feature_report")
        return reply[1:]

    def close(self):
        self.dev.close()


def backend():
    return LinuxHidraw if sys.platform.startswith("linux") else Hidapi


def find_one(kind):
    found = kind.find()
    if not found:
        raise Fail(tr("Keyboard not found. Connect the cable and move the switch on the back to USB.",
                      "Клавиатура не найдена. Подключите кабель и поставьте переключатель сзади на USB."))
    if len(found) > 1:
        raise Fail(tr("More than one keyboard found. Leave only one connected.",
                      "Найдено несколько клавиатур. Оставьте подключённой одну."))
    return found[0]


def send(dev, packets):
    for p in packets:
        dev.write(p)
        if p[0] == 0x04:
            try:
                # EN: the keyboard expects its reply to be read; a refusal is normal
                # RU: клавиатура ждёт, что её ответ прочитают; отказ это нормально
                dev.read()
            except OSError:
                pass
        time.sleep(0.01)
    time.sleep(0.1)


# --- commands · команды ---

def parse(argv):
    ap = argparse.ArgumentParser(
        prog="ak820pro.py", description=tr(*__doc__[4:].replace("\n  ", "\n").split("\nRU: ")),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version="ak820-pro-tool " + VERSION)
    sub = ap.add_subparsers(dest="command", metavar="command")
    sub.required = True
    sub.add_parser("list", help="show the keyboard, change nothing")
    dry = argparse.ArgumentParser(add_help=False)
    dry.add_argument("--dry-run", action="store_true", help="print the packets, do not touch the keyboard")
    sub.add_parser("time", parents=[dry], help="set the clock to the time of this computer")
    s = sub.add_parser("sleep", parents=[dry], help="set the sleep timer")
    s.add_argument("minutes", choices=list(SLEEP))
    s.add_argument("--response", type=int, choices=range(1, 6), metavar="1-5",
                   help="key response level, only for 0c45:800a (default 3)")
    s.add_argument("--pid", choices=["8009", "800a"], default="8009",
                   help="model for --dry-run (default 8009)")
    return ap.parse_args(argv)


def build(args, pid):
    if args.command == "time":
        return time_packets(datetime.now())
    if args.response and pid != 0x800A:
        raise Fail(tr("--response works only with 0c45:800a.", "--response работает только с 0c45:800a."))
    return sleep_packets(pid, args.minutes, args.response or 3)


def run(args):
    if getattr(args, "dry_run", False):
        for p in build(args, int(getattr(args, "pid", "8009"), 16)):
            print(p.hex())
        return
    kind = backend()
    pid, path = find_one(kind)
    if args.command == "list":
        shown = path.decode(errors="replace") if isinstance(path, bytes) else path
        print("%s  %04x:%04x  %s" % (MODELS[pid], VID, pid, shown))
        return
    # EN: refuse wrong options before opening the keyboard
    # RU: неверные параметры отклоняются до открытия клавиатуры
    build(args, pid)
    try:
        dev = kind(path)
    except OSError as e:
        raise Fail(tr("Cannot open the keyboard (%s). See \"No access\" in the README.",
                      "Не удалось открыть клавиатуру (%s). См. «Нет доступа» в README.") % e)
    try:
        packets = build(args, pid)
        send(dev, packets)
    except OSError as e:
        raise Fail(tr("The keyboard did not accept the command: %s", "Клавиатура не приняла команду: %s") % e)
    finally:
        dev.close()
    if args.command == "time":
        d = packets[2]
        print(tr("Sent to the keyboard: ", "Отправлено в клавиатуру: ")
              + "20%02d-%02d-%02d %02d:%02d:%02d" % tuple(d[3:9]))
    else:
        print(tr("Sent to the keyboard: sleep timer ", "Отправлено в клавиатуру: таймер сна ") + args.minutes)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    try:
        run(parse(argv))
    except Fail as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
