# Unicorn EEG recorder for Windows

Use a Unicorn Hybrid Black headset with a Bluetooth serial port.
The ZIP includes pySerial. You need Python 3 with venv and pip.
You can run all commands offline in PowerShell or Command Prompt.

## Set up once on each computer

Select **Code > Download ZIP** on GitHub. Extract the ZIP. Open a terminal in the extracted folder.
If Windows does not recognize py, replace py -3 with python.

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r requirements.txt

You can use the Python executable directly. Activation is optional.
Create a new environment if you move the folder to another computer.

## Record

Pair the headset in Windows Bluetooth settings. Close other programs that use it.

Start the recorder.

    .\.venv\Scripts\python.exe record.py

The recorder shows a numbered list of serial ports. Enter the number for the outgoing
Bluetooth port of your headset. Windows can show the headset name if it is available.
If the names are unclear, check the COM Ports tab in More Bluetooth settings.
Enter Q to quit without opening a port.

Use --list to show the menu without recording. Use --port COM5 to skip the menu.

Check that the sample count increases. Keep the computer awake. Press Ctrl+C to stop.
Enter %USERPROFILE%\UnicornEEG in File Explorer to see the CSV files.

To record for 60 seconds and specify a new file, use this command.

    .\.venv\Scripts\python.exe record.py --seconds 60 --output session.csv

The recorder does not replace existing files. If the connection fails, check the partial CSV file.

## Data

Each row contains one complete sample. The nominal rate is 250 samples per second.
The program applies no software filters, averaging, or reference changes.

- eeg1_counts through eeg8_counts contain the original signed 24-bit values in device order.
- The corresponding uV columns use 4,500,000 / 50,331,642 microvolts per count.
- counter is the unsigned 32-bit headset sample number. Use counter differences and the nominal 4 ms interval for relative time. Allow for wrap at 2^32.
- counter_break is 1 if the counter skips, repeats, or moves back unexpectedly. The program does not fill gaps.
- host_unix_ns is the computer time when the read finished, in nanoseconds since the Unix epoch. Bluetooth can delay delivery. This value does not give the exact acquisition time.
- acc and gyro contain raw motion counts. status_raw contains the full battery and status byte.

See the [Unicorn serial reference implementation](https://gist.github.com/robertoostenveld/6f5f765268847f684585be9e60ecfb67).
The recording test uses a simulated serial device. Check the signal with your headset before you collect study data.
