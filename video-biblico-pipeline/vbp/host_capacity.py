"""Read-only local host inventory. Does not execute workloads or probe cloud."""
from __future__ import annotations
import os
import platform
import shutil
import sys

def _memory_bytes() -> int | None:
    if sys.platform == "win32":
        try:
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength",ctypes.c_ulong),("dwMemoryLoad",ctypes.c_ulong),
                            ("ullTotalPhys",ctypes.c_ulonglong),("ullAvailPhys",ctypes.c_ulonglong),
                            ("ullTotalPageFile",ctypes.c_ulonglong),("ullAvailPageFile",ctypes.c_ulonglong),
                            ("ullTotalVirtual",ctypes.c_ulonglong),("ullAvailVirtual",ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual",ctypes.c_ulonglong)]
            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullTotalPhys)
        except (AttributeError, OSError, TypeError):
            return None
    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            size = os.sysconf("SC_PAGE_SIZE")
            if isinstance(pages,int) and isinstance(size,int) and pages > 0 and size > 0:
                return pages * size
        except (ValueError, OSError, AttributeError):
            return None
    return None

def inspect_host() -> dict:
    logical_cpus = os.cpu_count()
    return {
        "platform": platform.system().lower() or "unknown",
        "architecture": platform.machine() or "unknown",
        "logical_cpu_count": logical_cpus if isinstance(logical_cpus,int) and logical_cpus > 0 else None,
        "total_memory_bytes": _memory_bytes(),
        "ffmpeg_path": shutil.which("ffmpeg"),
        "gpu": {"status":"NOT_PROBED","vendor":None,"encoder_acceleration":"NOT_VERIFIED"},
        "cloud": {"status":"NOT_PROBED"},
        "execution_authorized": False,
        "resource_limits_enforced": False,
    }
