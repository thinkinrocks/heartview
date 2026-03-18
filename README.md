# HeartView

Real-time PPG (photoplethysmography) visualizer for [EmotiBit](https://www.emotibit.com/).

Reads PPG data from a Lab Streaming Layer (LSL) stream, applies a bandpass filter to isolate heartbeats, and displays:

- A **pulsating red circle** that grows and shrinks with each heartbeat
- A **scrolling waveform graph** showing both raw and filtered PPG signals
- **Interactive sliders** to tune the filter in real time

## Prerequisites

- **Python 3.10+** — [Download here](https://www.python.org/downloads/)
- **An LSL stream** publishing EmotiBit PPG data

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/thinkinrocks/heartview.git
cd heartview
```

### 2. Create a virtual environment

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (Command Prompt):**

```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Usage

1. Connect to a network with the EmotiBit LSL streamer.
2. Run HeartView:

```bash
python main.py
```

3. A window will open with the pulsating circle and waveform graph.

## Controls

| Control | What it does |
|---|---|
| **IR / Red / Green** | Select which PPG channel to display |
| **Low BPM** | Lower bound of the bandpass filter (default: 40 BPM) |
| **High BPM** | Upper bound of the bandpass filter (default: 200 BPM) |
| **Order** | Butterworth filter order — higher = sharper cutoff (default: 3) |
| **Norm win(s)** | Normalization window in seconds — how much history is used to scale the circle (default: 1s) |
| **Min R / Max R** | Minimum and maximum circle radius |

Close the window to stop.

## Troubleshooting

**"No EmotiBit_PPG stream found"**
Make sure the LSL streamer is running and the EmotiBit is connected before starting HeartView.

**"FigureCanvasAgg is non-interactive"**
PyQt6 is not installed or not detected. Reinstall it:

```bash
pip install PyQt6
```

**No visible pulse / noisy signal**
- Try switching channels with the IR / Red / Green selector — IR usually has the strongest signal.
- Make sure the sensor has good skin contact.
- Adjust the Low BPM and High BPM sliders to narrow the filter range.
