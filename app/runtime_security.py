"""Filesystem safeguards for local OpsPilot runtime data."""

import os
import stat
from pathlib import Path


def secure_directory(path):
    """Create or restrict an owned runtime directory."""

    path = Path(path)

    if path.is_symlink():
        raise ValueError("Unsafe runtime directory.")

    path.mkdir(mode=0o700, parents=True, exist_ok=True)

    info = path.lstat()

    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
    ):
        raise ValueError("Unsafe runtime directory.")

    path.chmod(0o700)
    return path


def secure_existing_file(path):
    """Restrict an existing owned regular file."""

    path = Path(path)

    if path.is_symlink():
        raise ValueError("Unsafe runtime file.")

    if not path.exists():
        return False

    flags = (
        os.O_RDONLY
        | os.O_NOFOLLOW
        | os.O_NONBLOCK
    )

    fd = os.open(path, flags)

    try:
        info = os.fstat(fd)

        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
        ):
            raise ValueError("Unsafe runtime file.")

        os.fchmod(fd, 0o600)

    finally:
        os.close(fd)

    return True


def secure_runtime_file(path):
    """Prepare a private runtime file without truncating it."""

    path = Path(path)
    secure_directory(path.parent)

    if secure_existing_file(path):
        return path

    fd = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | os.O_NOFOLLOW,
        0o600
    )

    os.close(fd)
    return path



def open_private_file(path, mode, encoding=None):
    """Open a regular owned file using no-follow flags."""

    path = Path(path)

    if mode not in ("x", "r", "rb", "a"):
        raise ValueError("Unsupported private file mode.")

    if mode in ("x", "a"):
        secure_directory(path.parent)
    else:
        if path.parent.is_symlink():
            raise ValueError("Unsafe runtime directory.")

    flags = os.O_NOFOLLOW | os.O_NONBLOCK

    if mode == "x":
        flags |= os.O_WRONLY | os.O_CREAT | os.O_EXCL
    elif mode == "a":
        flags |= os.O_WRONLY | os.O_CREAT | os.O_APPEND
    else:
        flags |= os.O_RDONLY

    fd = os.open(path, flags, 0o600)

    try:
        info = os.fstat(fd)

        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
        ):
            raise ValueError("Unsafe runtime file.")

        os.fchmod(fd, 0o600)

        file = os.fdopen(
            fd, mode, encoding=encoding
        )

    except BaseException:
        os.close(fd)
        raise

    return file
