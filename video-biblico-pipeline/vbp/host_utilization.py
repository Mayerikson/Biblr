"""Read-only host utilization snapshots; no workload or OS enforcement."""
import sys
import time
from pathlib import Path

def _linux_cpu():
    fields = Path("/proc/stat").read_text().splitlines()[0].split()
    if fields[0] != "cpu" or len(fields) < 5:
        raise ValueError("invalid cpu counters")
    values = list(map(int, fields[1:9]))
    return sum(values), values[3] + (values[4] if len(values)>4 else 0)

def _linux_memory():
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, _, value = line.partition(":")
        if key in ("MemTotal", "MemAvailable"):
            values[key] = int(value.split()[0])
    return _memory_percent(values["MemTotal"], values["MemAvailable"])

def _memory_percent(total, available):
    if total <= 0 or not 0 <= available <= total:
        return None
    return 100 * (total-available)/total

def _windows_cpu():
    import ctypes
    from ctypes import wintypes
    idle, kernel, user = (wintypes.FILETIME() for _ in range(3))
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise OSError("GetSystemTimes failed")
    def ticks(v):
        return (v.dwHighDateTime << 32) | v.dwLowDateTime
    return ticks(kernel)+ticks(user), ticks(idle)

def _windows_memory():
    import ctypes
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length",ctypes.c_ulong),("load",ctypes.c_ulong)] + [(name,ctypes.c_ulonglong) for name in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("GlobalMemoryStatusEx failed")
    return _memory_percent(status.total,status.available)

def _cpu_percent(before, after):
    total, idle = after[0]-before[0], after[1]-before[1]
    if total <= 0 or not 0 <= idle <= total:
        return None
    return 100*(total-idle)/total

def sample_host_utilization():
    """Sample aggregate host CPU over 250ms and available physical RAM."""
    cpu = memory = None
    if sys.platform == "win32":
        read_cpu, read_memory = _windows_cpu, _windows_memory
    elif sys.platform.startswith("linux"):
        read_cpu, read_memory = _linux_cpu, _linux_memory
    else:
        return {"cpu_percent":None,"memory_percent":None,"status":"UNSUPPORTED"}
    try:
        before = read_cpu()
        time.sleep(0.25)
        cpu = _cpu_percent(before,read_cpu())
    except (OSError, ValueError, IndexError, AttributeError):
        pass
    try:
        memory = read_memory()
    except (OSError, ValueError, KeyError, IndexError, AttributeError):
        pass
    return {"cpu_percent":cpu,"memory_percent":memory,
            "status":"MEASURED" if cpu is not None and memory is not None else "INCOMPLETE"}
