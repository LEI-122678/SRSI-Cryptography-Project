import argparse
import getpass
import json
import math
import os
import sys
import warnings

from common.errors import StorageError
from common.transport import DEFAULT_TIMEOUT, loopback_address


def event(role: str, operation: str, *, status: str = "ok", **details: str | int | bool) -> None:
    record = {"role": role, "event": operation, "status": status, "pid": os.getpid(), **details}
    print(json.dumps(record, ensure_ascii=True, sort_keys=True), flush=True)


def read_password(from_stdin: bool) -> bytes:
    if from_stdin:
        # The demo writes exactly one line through an anonymous stdin pipe.
        if sys.stdin.isatty():
            raise StorageError("Password input requires a private stdin pipe.")
        password = sys.stdin.buffer.readline(1026).rstrip(b"\r\n")
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                password = getpass.getpass("Private key passphrase: ").encode("utf-8")
            except (EOFError, getpass.GetPassWarning) as error:
                raise StorageError("Hidden input is unavailable. Use an interactive terminal.") from error
    if not 1 <= len(password) <= 1023:
        raise StorageError("Private key passphrase length is invalid.")
    return password


def loopback(value: str) -> str:
    try:
        return loopback_address(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use an IPv4 loopback address, e.g. 127.0.0.1.") from error


def port(value: str) -> int:
    number = int(value)
    if not 0 <= number <= 65535:
        raise argparse.ArgumentTypeError("Use a TCP port between 0 and 65535.")
    return number


def positive_seconds(value: str) -> float:
    seconds = float(value)
    if not math.isfinite(seconds) or not 0 < seconds <= 3600:
        raise argparse.ArgumentTypeError("Use a timeout between 0 and 3600 seconds.")
    return seconds


def add_connection_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--timeout", type=positive_seconds, default=DEFAULT_TIMEOUT, help="TCP frame deadline in seconds")
    parser.add_argument("--password-stdin", action="store_true", help="Read one line from private stdin; for automation")
