"""Sai com 0 se este Python serve: 3.11 a 3.15, de 64 bits, como as bibliotecas que vêm no zip."""
import sys
import sysconfig

good = (3, 11) <= sys.version_info[:2] <= (3, 15) and (sys.platform != "win32" or sysconfig.get_platform() == "win-amd64")
raise SystemExit(0 if good else 1)
