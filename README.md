<p align="center"><img src="docs/banner.png" alt="ak820-pro-tool: clock and sleep timer of the Ajazz AK820 Pro keyboard" width="100%"></p>

<p align="center"><a href="#english">🇬🇧 English</a> · <a href="#russian">🇷🇺 Русский</a></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-a99be0?style=flat-square&amp;labelColor=231b4a" alt="License: MIT"></a>
  <img src="docs/badges/systems.svg" alt="Linux, Windows, macOS">
  <img src="docs/badges/python.svg" alt="Python 3.8+">
  <img src="docs/badges/usb-cable.svg" alt="Works over the USB cable">
</p>

<a id="contents"></a>

## 📖 Contents · Содержание

| 🇬🇧 English | 🇷🇺 Русский |
| --- | --- |
| [✨ What it does](#en-what) | [✨ Что умеет](#ru-what) |
| [🔌 Before you start](#en-before) | [🔌 Перед началом](#ru-before) |
| [🐧 Linux](#en-linux) | [🐧 Linux](#ru-linux) |
| [🪟 Windows](#en-windows) | [🪟 Windows](#ru-windows) |
| [🍎 macOS](#en-macos) | [🍎 macOS](#ru-macos) |
| [🌙 Sleep timer](#en-sleep) | [🌙 Таймер сна](#ru-sleep) |
| [⚙️ How it works](#en-how) | [⚙️ Как это работает](#ru-how) |
| [🧪 What is tested](#en-tested) | [🧪 Что проверено](#ru-tested) |
| [❓ Problems](#en-problems) | [❓ Если что-то не так](#ru-problems) |
| [🙏 Credits and license](#en-credits) | [🙏 Благодарности и лицензия](#ru-credits) |

<a id="english"></a>

# ⌨️ ak820-pro-tool

A small script that sets the **clock** and the **sleep timer** of the Ajazz (Epomaker) AK820 Pro keyboard. It runs on Linux, Windows and macOS and does not need the vendor's program.

<p align="center"><img src="docs/terminal.png" alt="Terminal: list shows the keyboard, time sets the clock, sleep 30 sets the timer, then the message when the keyboard is not connected" width="80%"></p>

<a id="en-what"></a>
## ✨ What it does

| Command | What it does |
|---|---|
| `time` | 🕒 sets the date and time on the keyboard's screen to those of your computer |
| `sleep never`, `sleep 1`, `sleep 5`, `sleep 30` | 🌙 sets the sleep timer, in minutes |
| `list` | 🔎 shows the connected keyboard, changes nothing |

Add `--dry-run` to `time` or `sleep` to see the packets without sending them.

The script does not touch the firmware, the lighting, the key map or the pictures on the screen.

<a id="en-before"></a>
## 🔌 Before you start

1. Connect the keyboard with the **USB cable**.
2. Move the switch on the back to **USB**.
3. Download `ak820pro.py` from this repo.

The settings can't be changed over Bluetooth or the 2.4 GHz receiver. Once they are set, you can switch back to wireless.

Supported USB IDs: `0c45:8009` and `0c45:800a`. The script ignores all other devices.

<a id="en-linux"></a>
## 🐧 Linux

You need Python 3.8 or newer and nothing else.

```sh
sudo python3 ak820pro.py time
sudo python3 ak820pro.py sleep 30
```

To run it without `sudo`, install the udev rule from this repo once, then reconnect the cable:

```sh
sudo install -m 644 linux/70-ak820-pro.rules /etc/udev/rules.d/
sudo udevadm control --reload
```

The rule opens only the settings channel, and only to the user who is logged in at the computer. The channels used for typing stay closed.

<a id="en-windows"></a>
## 🪟 Windows

Install [Python](https://www.python.org/downloads/windows/), then in PowerShell:

```powershell
py -m pip install hidapi
py ak820pro.py time
py ak820pro.py sleep 30
```

Close the vendor's program first, if it is running. Administrator rights should not be needed.

<a id="en-macos"></a>
## 🍎 macOS

In Terminal, in the folder with the script:

```sh
python3 -m venv .venv
.venv/bin/pip install hidapi
.venv/bin/python ak820pro.py time
.venv/bin/python ak820pro.py sleep 30
```

If macOS refuses access, allow your terminal in **System Settings → Privacy & Security → Input Monitoring** and try again.

<a id="en-sleep"></a>
## 🌙 Sleep timer

The timer has four values: never, 1, 5 and 30 minutes. A shorter time saves the battery. With `never` the keyboard does not have to wake up, but the battery runs down faster.

- The keyboard can't report its current value, so the script can't show it.
- On `0c45:800a` the sleep timer is stored together with the key response level. The script writes level 3 (about 8–9 ms); choose another with `--response 1` to `--response 5`.
- On `0c45:8009` the timer is documented in one place, but newer firmware may keep it in another. The script writes the same value to both. If your firmware is of the newer kind, the key response level changes too: 1, 2 or 3 for 1, 5 or 30 minutes. If keys begin to repeat, set `sleep 30`.

<a id="en-how"></a>
## ⚙️ How it works

<p align="center"><img src="docs/how-it-works.png" alt="How it works: the script builds four packets, sends them through hidraw on Linux or hidapi on Windows and macOS to the settings channel, the keyboard keeps the values" width="100%"></p>

The keyboard has a separate HID channel for settings, with usage page `0xFF13`. The script finds it, sends four feature reports of 64 bytes and closes it. Nothing stays running and nothing goes to the network.

<a id="en-tested"></a>
## 🧪 What is tested

| Where | State |
|---|---|
| Linux, unit tests on Python 3.8 and 3.14 | ✅ pass |
| Linux, virtual keyboard with the descriptor of a real `0c45:8009` | ✅ the packets arrive unchanged, both directly and through `hidapi` |
| Linux, real `0c45:8009` | ✅ `time` sets the right time on the screen; `sleep 30` is accepted, but how soon the keyboard falls asleep was not measured |
| Windows and macOS with a real keyboard | 🟡 not tried yet |
| Real `0c45:800a` | 🟡 not tried yet |

<a id="en-problems"></a>
## ❓ Problems

| What you see | What to do |
|---|---|
| `Keyboard not found` | Check the cable and the switch on the back: it must be on USB. Some cables only charge |
| `Cannot open the keyboard` | **No access.** Linux: use `sudo` or the udev rule. macOS: allow Input Monitoring. Windows: close the vendor's program |
| `The hidapi package is missing` | Install `hidapi`. If a package named `hid` is installed, remove it: it uses the same name |
| The clock is wrong again later | Run `time` again over the cable |

The messages are in English or Russian, by the language of your system. To choose: `AK820_LANG=en` or `AK820_LANG=ru`.

<a id="en-credits"></a>
## 🙏 Credits and license

The packet format was worked out by [gohv/EPOMAKER-Ajazz-AK820-Pro](https://github.com/gohv/EPOMAKER-Ajazz-AK820-Pro), a Linux program that also controls the lighting. The code here is written separately.

This project is not connected with Ajazz or Epomaker. License: [MIT](LICENSE).

<a id="russian"></a>

# ⌨️ ak820-pro-tool

Небольшой скрипт, который ставит **часы** и **таймер сна** на клавиатуре Ajazz (Epomaker) AK820 Pro. Работает на Linux, Windows и macOS, программа производителя не нужна.

<p align="center"><img src="docs/terminal.png" alt="Терминал: list показывает клавиатуру, time ставит часы, sleep 30 ставит таймер, затем сообщение, когда клавиатура не подключена" width="80%"></p>

<a id="ru-what"></a>
## ✨ Что умеет

| Команда | Что делает |
|---|---|
| `time` | 🕒 ставит на экране клавиатуры дату и время компьютера |
| `sleep never`, `sleep 1`, `sleep 5`, `sleep 30` | 🌙 ставит таймер сна, в минутах |
| `list` | 🔎 показывает подключённую клавиатуру, ничего не меняет |

Добавьте `--dry-run` к `time` или `sleep`, чтобы увидеть пакеты без отправки.

Скрипт не трогает прошивку, подсветку, раскладку клавиш и картинки на экране.

<a id="ru-before"></a>
## 🔌 Перед началом

1. Подключите клавиатуру **кабелем USB**.
2. Поставьте переключатель сзади на **USB**.
3. Скачайте `ak820pro.py` из этого репозитория.

По Bluetooth и через приёмник 2,4 ГГц настройки не меняются. Когда всё настроено, можно вернуться на беспроводную связь.

Поддерживаются USB ID `0c45:8009` и `0c45:800a`. Остальные устройства скрипт не трогает.

<a id="ru-linux"></a>
## 🐧 Linux

Нужен только Python 3.8 или новее.

```sh
sudo python3 ak820pro.py time
sudo python3 ak820pro.py sleep 30
```

Чтобы запускать без `sudo`, один раз установите правило udev из этого репозитория и переподключите кабель:

```sh
sudo install -m 644 linux/70-ak820-pro.rules /etc/udev/rules.d/
sudo udevadm control --reload
```

Правило открывает только канал настроек и только пользователю, который вошёл в систему за этим компьютером. Каналы, по которым идёт набор текста, остаются закрытыми.

<a id="ru-windows"></a>
## 🪟 Windows

Установите [Python](https://www.python.org/downloads/windows/), затем в PowerShell:

```powershell
py -m pip install hidapi
py ak820pro.py time
py ak820pro.py sleep 30
```

Если запущена программа производителя, сначала закройте её. Права администратора не должны понадобиться.

<a id="ru-macos"></a>
## 🍎 macOS

В Терминале, в папке со скриптом:

```sh
python3 -m venv .venv
.venv/bin/pip install hidapi
.venv/bin/python ak820pro.py time
.venv/bin/python ak820pro.py sleep 30
```

Если macOS не даёт доступ, разрешите его своему терминалу в **Системные настройки → Конфиденциальность и безопасность → Мониторинг ввода** и повторите.

<a id="ru-sleep"></a>
## 🌙 Таймер сна

У таймера четыре значения: никогда, 1, 5 и 30 минут. Чем меньше время, тем дольше живёт батарея. С `never` клавиатуре не нужно просыпаться, но батарея садится быстрее.

- Клавиатура не сообщает текущее значение, поэтому скрипт не может его показать.
- На `0c45:800a` таймер хранится вместе с уровнем отклика клавиш. Скрипт пишет уровень 3 (около 8–9 мс); другой можно выбрать от `--response 1` до `--response 5`.
- На `0c45:8009` место таймера известно, но более новая прошивка может хранить его в другом. Скрипт пишет одно и то же значение в оба. Если прошивка нового типа, вместе с таймером изменится и отклик клавиш: уровень 1, 2 или 3 для 1, 5 или 30 минут. Если клавиши начали двоить, поставьте `sleep 30`.

<a id="ru-how"></a>
## ⚙️ Как это работает

<p align="center"><img src="docs/how-it-works.png" alt="Как это работает: скрипт собирает четыре пакета и отправляет их через hidraw в Linux или hidapi в Windows и macOS в канал настроек, клавиатура хранит значения сама" width="100%"></p>

У клавиатуры есть отдельный HID-канал для настроек, с usage page `0xFF13`. Скрипт находит его, отправляет четыре feature-отчёта по 64 байта и закрывает. В фоне ничего не остаётся, в сеть ничего не уходит.

<a id="ru-tested"></a>
## 🧪 Что проверено

| Где | Состояние |
|---|---|
| Linux, тесты на Python 3.8 и 3.14 | ✅ проходят |
| Linux, виртуальная клавиатура с дескриптором настоящей `0c45:8009` | ✅ пакеты доходят без изменений, и напрямую, и через `hidapi` |
| Linux, настоящая `0c45:8009` | ✅ `time` ставит на экранчике верное время; `sleep 30` принимается, но через сколько клавиатура засыпает, не замеряли |
| Windows и macOS с настоящей клавиатурой | 🟡 ещё не проверено |
| Настоящая `0c45:800a` | 🟡 ещё не проверено |

<a id="ru-problems"></a>
## ❓ Если что-то не так

| Что видно | Что сделать |
|---|---|
| `Клавиатура не найдена` | Проверьте кабель и переключатель сзади: он должен стоять на USB. Некоторые кабели только заряжают |
| `Не удалось открыть клавиатуру` | **Нет доступа.** Linux: `sudo` или правило udev. macOS: разрешите мониторинг ввода. Windows: закройте программу производителя |
| `Нет пакета hidapi` | Установите `hidapi`. Если стоит пакет `hid`, удалите его: у них одно имя |
| Часы потом снова сбились | Запустите `time` ещё раз по кабелю |

Сообщения на русском или английском, по языку системы. Выбрать самому: `AK820_LANG=ru` или `AK820_LANG=en`.

<a id="ru-credits"></a>
## 🙏 Благодарности и лицензия

Формат пакетов разобран в [gohv/EPOMAKER-Ajazz-AK820-Pro](https://github.com/gohv/EPOMAKER-Ajazz-AK820-Pro), это программа для Linux, которая управляет ещё и подсветкой. Код здесь написан отдельно.

Проект не связан с Ajazz и Epomaker. Лицензия: [MIT](LICENSE).
