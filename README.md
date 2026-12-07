# Unicorn EEG recorder

Record eight raw EEG channels at 250 Hz from a Unicorn Hybrid Black headset on Windows.

## Setup

Install Python 3 and pair the headset via Bluetooth. Run these commands once in the project folder. The package includes pySerial for offline installation.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r requirements.txt
```

## Record

```powershell
.\.venv\Scripts\python.exe record.py
```

Select the outgoing Bluetooth port by number. Press **Ctrl+C** to stop.

Find the CSV files in `%USERPROFILE%\UnicornEEG`.
