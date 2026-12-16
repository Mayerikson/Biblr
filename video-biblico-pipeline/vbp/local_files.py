"""Filesystem primitives for serialized, non-following local updates."""
from __future__ import annotations

import errno
import os
import stat
from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import uuid4


def _redirected(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


@contextmanager
def _pin_windows_directory(path: Path):
    # Deny delete/write sharing on each directory handle while walking the
    # path. This prevents renames and in-place reparse changes during updates.
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    with ExitStack() as stack:
        for directory in [*reversed(path.parents), path]:
            handle = create(str(directory), 0x80, 1, None, 3, 0x02200000, None)
            if handle == ctypes.c_void_p(-1).value:
                raise ctypes.WinError(ctypes.get_last_error())
            stack.callback(close, handle)
            info = directory.lstat()
            if _redirected(info) or not stat.S_ISDIR(info.st_mode):
                raise ValueError("diretório de atualização redirecionado")
        yield


class LocalDirectory:
    """Operate relative to a pinned directory; replace entries without writing through them."""

    def __init__(self, path: Path, fd: int | None):
        self.path, self.fd = path, fd

    def _entry(self, name: str) -> str | Path:
        if not name or name in {".", ".."} or any(char in name for char in "/\\:"):
            raise ValueError("nome de arquivo local inválido")
        return self.path / name if self.fd is None else name

    def check(self, name: str) -> os.stat_result | None:
        entry = self._entry(name)
        try:
            info = os.stat(entry, dir_fd=self.fd, follow_symlinks=False)
        except FileNotFoundError:
            return None
        if _redirected(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"{name}: destino simbólico, compartilhado ou irregular")
        return info

    def _open(self, name: str, flags: int) -> int:
        entry = self._entry(name)
        fd = os.open(entry, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0),
                     0o600, dir_fd=self.fd)
        try:
            expected = self.check(name)
            actual = os.fstat(fd)
            if expected is None or not os.path.samestat(expected, actual):
                raise ValueError(f"{name}: arquivo mudou durante a abertura")
        except BaseException:
            os.close(fd)
            raise
        return fd

    def read(self, name: str, *, limit: int | None = None) -> bytes | None:
        if self.check(name) is None:
            return None
        with os.fdopen(self._open(name, os.O_RDONLY), "rb") as stream:
            data = stream.read() if limit is None else stream.read(limit + 1)
        if limit is not None and len(data) > limit:
            raise ValueError(f"{name}: arquivo excede limite de leitura")
        return data

    def ensure_directory(self, name: str) -> None:
        entry = self._entry(name)
        try:
            os.mkdir(entry, dir_fd=self.fd)
        except FileExistsError:
            pass
        info = os.stat(entry, dir_fd=self.fd, follow_symlinks=False)
        if _redirected(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"{name}: diretório redirecionado ou inválido")

    def sync(self) -> None:
        if self.fd is not None:
            os.fsync(self.fd)

    def unlink(self, name: str) -> None:
        os.unlink(self._entry(name), dir_fd=self.fd)
        self.sync()

    def _check_bound_directory(self) -> None:
        if self.fd is not None and not os.path.samestat(self.path.lstat(), os.fstat(self.fd)):
            raise ValueError("diretório de atualização mudou durante a operação")

    def replace(self, name: str, data: bytes) -> None:
        self._check_bound_directory()
        self.check(name)
        temporary = f".{uuid4().hex}.tmp"
        fd = self._open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        moved = False
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
                staged = os.fstat(stream.fileno())
            self._check_bound_directory()
            self.check(name)
            if self.fd is None:
                os.replace(self._entry(temporary), self._entry(name))
            else:
                os.replace(temporary, name, src_dir_fd=self.fd, dst_dir_fd=self.fd)
            moved = True
            published = self.check(name)
            if published is None or not os.path.samestat(staged, published):
                raise ValueError(f"{name}: destino substituído durante a publicação")
            self.sync()
        finally:
            if not moved:
                try:
                    self.unlink(temporary)
                except FileNotFoundError:
                    pass

    @contextmanager
    def lock(self, name: str, *, wait: bool = True):
        self.check(name)
        try:
            fd = self._open(name, os.O_RDWR | os.O_CREAT | os.O_EXCL)
        except FileExistsError:
            fd = self._open(name, os.O_RDWR)
        try:
            if os.name == "nt":
                import msvcrt
                mode = msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK
                msvcrt.locking(fd, mode, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
            current = self.check(name)
            if current is None or not os.path.samestat(current, os.fstat(fd)):
                raise OSError(errno.EBUSY, "arquivo de bloqueio substituído")
            yield
        finally:
            os.close(fd)


@contextmanager
def pinned_directory(path: Path):
    path = Path(os.path.abspath(path))
    if os.name == "nt":
        with _pin_windows_directory(path):
            yield LocalDirectory(path, None)
        return

    with ExitStack() as stack:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
        fd = os.open(path.anchor, flags)
        stack.callback(os.close, fd)
        for part in path.parts[1:]:
            fd = os.open(part, flags, dir_fd=fd)
            stack.callback(os.close, fd)
        yield LocalDirectory(path, fd)


@contextmanager
def lock_episode(workspace: Path, episode_id: str):
    """Share the pipeline's nonblocking lock with manual episode recovery."""
    from .state import sha256_text

    with pinned_directory(workspace) as directory:
        directory.ensure_directory(".episode-locks")
    key = sha256_text(os.path.normcase(str((workspace / "episodios" / episode_id).resolve())))
    with pinned_directory(workspace / ".episode-locks") as directory, directory.lock(key, wait=False):
        yield
