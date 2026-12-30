# Security policy

## What this project touches

- **Only one keyboard.** The script opens a device only if its USB ID is `0c45:8009` or `0c45:800a`, and only its settings channel (usage page `0xFF13`, or interface 3 when the system does not report the usage page). It does not read what you type.
- **It writes** four 64-byte reports: the clock or the sleep timer. It has no commands for the firmware.
- **The udev rule** gives the logged-in user access to interface 3 only. The interfaces used for typing keep their usual permissions.
- **Network and files:** none. The script does not connect anywhere and does not write files.
- **Dependency:** `hidapi` on Windows and macOS. None on Linux.
- **The tests** use a fake keyboard.

## Reporting a vulnerability

Please use GitHub's private reporting: **Security → Report a vulnerability** on this repository.
Do not open a public issue for security problems.

## Supported versions

Only the latest release.
