"""
HeartView — Real-time PPG visualizer using LSL and matplotlib.

Connects to an EmotiBit PPG stream, bandpass-filters the signal to isolate
heartbeats (40-200 BPM), and displays a pulsating red circle alongside a
scrolling waveform graph.
"""

import matplotlib
matplotlib.use("QtAgg")

from collections import deque
from scipy.signal import butter, sosfilt, sosfilt_zi
import pylsl
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.widgets import Slider, RadioButtons


# ── Settings ────────────────────────────────────────────────────────────────

CHANNEL_LABELS = ["IR", "Red", "Green"]
CHANNEL_COLORS = ["#ff4444", "#44ff44", "#4444ff"]

DEFAULT_LO_BPM = 40
DEFAULT_HI_BPM = 200
DEFAULT_FILTER_ORDER = 3
DEFAULT_NORM_WINDOW = 1.0   # seconds
DEFAULT_MIN_RADIUS = 0.5
DEFAULT_MAX_RADIUS = 1.3
GRAPH_SECONDS = 8


# ── Filter helpers ──────────────────────────────────────────────────────────

def make_bandpass(order, lo_bpm, hi_bpm, sample_rate):
    """Build a Butterworth bandpass filter for the given BPM range."""
    lo_hz = lo_bpm / 60.0
    hi_hz = min(hi_bpm / 60.0, sample_rate / 2.0 * 0.95)
    sos = butter(order, [lo_hz, hi_hz], btype="bandpass", fs=sample_rate, output="sos")
    zi = sosfilt_zi(sos) * 0.0
    return sos, zi


def filter_sample(sos, zi, value):
    """Push one sample through the filter."""
    out, zi = sosfilt(sos, [value], zi=zi)
    return out[0], zi


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    # Connect to PPG stream
    print("Looking for EmotiBit_PPG stream...")
    streams = pylsl.resolve_streams(wait_time=5.0)
    ppg_streams = [s for s in streams if s.name() == "EmotiBit_PPG"]
    if not ppg_streams:
        print("No EmotiBit_PPG stream found.")
        return

    inlet = pylsl.StreamInlet(ppg_streams[0])
    n_channels = inlet.info().channel_count()
    sample_rate = inlet.info().nominal_srate()
    print(f"Connected: {n_channels} ch @ {sample_rate} Hz")

    # Create one bandpass filter per channel
    filters = []
    for i in range(n_channels):
        sos, zi = make_bandpass(DEFAULT_FILTER_ORDER, DEFAULT_LO_BPM, DEFAULT_HI_BPM, sample_rate)
        filters.append([sos, zi])

    # Data buffers
    graph_len = int(sample_rate * GRAPH_SECONDS)
    norm_window_len = int(sample_rate * DEFAULT_NORM_WINDOW)

    norm_bufs = []
    graph_filtered = []
    for i in range(n_channels):
        norm_bufs.append(deque(maxlen=norm_window_len))
        graph_filtered.append(deque([0.0] * graph_len, maxlen=graph_len))
    graph_raw = deque([0.0] * graph_len, maxlen=graph_len)

    active_channel = 0
    raw_dc = None  # tracks DC offset for raw display

    # ── Build the UI ──

    plt.ion()
    fig = plt.figure(figsize=(7, 10))
    fig.patch.set_facecolor("black")

    # Pulsating circle
    ax_circle = fig.add_axes([0.05, 0.58, 0.9, 0.39])
    ax_circle.set_xlim(-1.5, 1.5)
    ax_circle.set_ylim(-1.5, 1.5)
    ax_circle.set_aspect("equal")
    ax_circle.axis("off")
    circle = patches.Circle((0, 0), 1.0, color="red")
    ax_circle.add_patch(circle)

    # Waveform graph: raw on left axis, filtered on right axis
    ax_raw = fig.add_axes([0.1, 0.38, 0.75, 0.18])
    ax_raw.set_facecolor("black")
    ax_raw.tick_params(colors="#662222", labelsize=7)
    ax_raw.set_xlim(0, graph_len)
    ax_raw.set_ylabel("Raw AC", color="#662222", fontsize=8)
    for spine in ax_raw.spines.values():
        spine.set_color("#333333")
    line_raw, = ax_raw.plot([0.0] * graph_len, color="#662222", linewidth=1, alpha=0.4)

    ax_filt = ax_raw.twinx()
    ax_filt.tick_params(colors="red", labelsize=7)
    ax_filt.set_ylabel("Filtered", color="red", fontsize=8)
    line_filt, = ax_filt.plot([0.0] * graph_len, color=CHANNEL_COLORS[0], linewidth=1.5)

    # Filtered value readout
    value_text = fig.text(0.5, 0.35, "--", ha="center", va="center",
                          fontsize=12, color="white")

    # Channel selector (IR / Red / Green)
    labels = CHANNEL_LABELS[:n_channels]
    radio = None
    if n_channels > 1:
        ax_radio = fig.add_axes([0.88, 0.42, 0.11, 0.12], facecolor="black")
        radio = RadioButtons(ax_radio, labels, active=0, activecolor="red")
        for lbl in radio.labels:
            lbl.set_color("white")
            lbl.set_fontsize(9)

    # Sliders
    slider_bg = "#401010"

    ax1 = fig.add_axes([0.25, 0.27, 0.55, 0.02], facecolor=slider_bg)
    s_lo = Slider(ax1, "Low BPM", 20, 80, valinit=DEFAULT_LO_BPM, valstep=1, color="red")

    ax2 = fig.add_axes([0.25, 0.23, 0.55, 0.02], facecolor=slider_bg)
    s_hi = Slider(ax2, "High BPM", 100, 240, valinit=DEFAULT_HI_BPM, valstep=1, color="red")

    ax3 = fig.add_axes([0.25, 0.19, 0.55, 0.02], facecolor=slider_bg)
    s_order = Slider(ax3, "Order", 1, 5, valinit=DEFAULT_FILTER_ORDER, valstep=1, color="red")

    ax4 = fig.add_axes([0.25, 0.15, 0.55, 0.02], facecolor=slider_bg)
    s_norm = Slider(ax4, "Norm win(s)", 1.0, 8.0, valinit=DEFAULT_NORM_WINDOW, color="red")

    ax5 = fig.add_axes([0.25, 0.11, 0.55, 0.02], facecolor=slider_bg)
    s_min_r = Slider(ax5, "Min R", 0.1, 1.0, valinit=DEFAULT_MIN_RADIUS, color="red")

    ax6 = fig.add_axes([0.25, 0.07, 0.55, 0.02], facecolor=slider_bg)
    s_max_r = Slider(ax6, "Max R", 0.8, 1.5, valinit=DEFAULT_MAX_RADIUS, color="red")

    for s in [s_lo, s_hi, s_order, s_norm, s_min_r, s_max_r]:
        s.label.set_color("white")
        s.valtext.set_color("white")

    # ── Slider callbacks ──

    def rebuild_filters(_=None):
        for i in range(n_channels):
            sos, zi = make_bandpass(int(s_order.val), s_lo.val, s_hi.val, sample_rate)
            filters[i] = [sos, zi]

    def update_norm_window(val):
        new_len = int(sample_rate * val)
        for i in range(n_channels):
            norm_bufs[i] = deque(norm_bufs[i], maxlen=new_len)

    def on_channel_select(label):
        nonlocal active_channel
        active_channel = labels.index(label)
        line_filt.set_color(CHANNEL_COLORS[active_channel])

    s_lo.on_changed(rebuild_filters)
    s_hi.on_changed(rebuild_filters)
    s_order.on_changed(rebuild_filters)
    s_norm.on_changed(update_norm_window)
    if radio:
        radio.on_clicked(on_channel_select)

    # ── Render loop ──

    while plt.fignum_exists(fig.number):
        # Read all available samples from LSL
        sample, _ = inlet.pull_sample(timeout=0.0)
        while sample is not None:
            # Filter each channel
            for ch in range(n_channels):
                sos, zi = filters[ch]
                filtered, zi = filter_sample(sos, zi, sample[ch])
                filters[ch] = [sos, zi]
                norm_bufs[ch].append(filtered)
                graph_filtered[ch].append(filtered)

            # Track raw signal with DC removed for display
            raw_val = sample[active_channel]
            if raw_dc is None:
                raw_dc = raw_val
            else:
                raw_dc = 0.02 * raw_val + 0.98 * raw_dc
            graph_raw.append(raw_val - raw_dc)

            sample, _ = inlet.pull_sample(timeout=0.0)

        # Update circle size
        buf = norm_bufs[active_channel]
        if len(buf) >= 10:
            val = buf[-1]
            mn = min(buf)
            mx = max(buf)
            span = mx - mn
            if span > 0:
                normalized = (val - mn) / span
                normalized = max(0.0, min(1.0, normalized))
                radius = s_min_r.val + normalized * (s_max_r.val - s_min_r.val)
                circle.set_radius(radius)
            value_text.set_text(f"{val:.2f}")

        # Update graph lines
        filt_data = list(graph_filtered[active_channel])
        raw_data = list(graph_raw)
        line_filt.set_ydata(filt_data)
        line_raw.set_ydata(raw_data)

        # Auto-scale y axes
        if len(raw_data) > 20:
            lo = min(raw_data)
            hi = max(raw_data)
            margin = (hi - lo) * 0.1 or 1.0
            ax_raw.set_ylim(lo - margin, hi + margin)

        if len(filt_data) > 20:
            lo = min(filt_data)
            hi = max(filt_data)
            margin = (hi - lo) * 0.1 or 1.0
            ax_filt.set_ylim(lo - margin, hi + margin)

        fig.canvas.draw_idle()
        fig.canvas.flush_events()
        plt.pause(0.03)

    print("Window closed.")


if __name__ == "__main__":
    main()
