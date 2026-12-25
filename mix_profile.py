"""Optional process-only sampling for the offline mix benchmark. No child processes."""
import os
from pathlib import Path
import sys
import threading
import time


def resident_bytes():
    if sys.platform.startswith("linux"):
        return int(Path("/proc/self/statm").read_text().split()[1])*os.sysconf("SC_PAGE_SIZE")
    if os.name == "nt":
        import ctypes as c

        class Counters(c.Structure):
            _fields_ = [("size", c.c_uint32), ("faults", c.c_uint32),
                        ("peak", c.c_size_t), ("working", c.c_size_t),
                        ("other", c.c_size_t * 6)]

        data = Counters()
        data.size = c.sizeof(data)
        if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(-1), c.byref(data), data.size):
            return data.working
    return None


class Profile:
    """Peak CPU in windows of at least 100 ms. 100 percent equals one logical CPU."""
    def __init__(self):
        self.stop = threading.Event()
        self.worker = threading.Thread(target=self.measure, daemon=True)
        self.rss = None
        self.peak = None
        self.windows = 0

    def tick(self):
        try:
            rss = resident_bytes()
        except (OSError, ValueError, IndexError):
            rss = None
        if rss is not None:
            self.rss = max(self.rss or 0, rss)
        now, cpu = time.perf_counter(), time.process_time()
        elapsed = now-self.last
        if elapsed >= .1:
            self.windows += 1
            self.peak = max(self.peak or 0, 100*(cpu-self.cpu)/elapsed)
            self.last, self.cpu = now, cpu

    def measure(self):
        while not self.stop.wait(.1):
            self.tick()

    def __enter__(self):
        self.last, self.cpu = time.perf_counter(), time.process_time()
        self.tick()
        self.worker.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.worker.join()
        self.tick()

    def summary(self):
        return dict(process_cpu_peak_pct=round(self.peak, 2) if self.windows else None,
                    cpu_windows=self.windows, process_rss_peak_bytes=self.rss)
