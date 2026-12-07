import argparse
import os
from collections.abc import Callable
from pathlib import Path

from loris_utils.parse import try_parse_int


def cli_int_argument(
    *,
    min: int | None = None,
    max: int | None = None,
) -> Callable[[str], int]:
    """
    Build a CLI path integer validator that converts the argument to an integer and validates
    its specified properties.
    """

    def parse_int_argument(value: str) -> int:
        integer = try_parse_int(value)

        if integer is None:
            raise argparse.ArgumentTypeError(f"{value} is not an integer")

        if min is not None and integer < min:
            raise argparse.ArgumentTypeError(f"{integer} must be at least {min}")

        if max is not None and integer > max:
            raise argparse.ArgumentTypeError(f"{integer} must be at most {max}")

        return integer

    return parse_int_argument


def cli_path_argument(
    *,
    resolve: bool = False,
    exists: bool = False,
    readable: bool = False,
    writable: bool = False,
    is_dir: bool = False,
    is_file: bool = False,
) -> Callable[[str], Path]:
    """
    Build a CLI path argument validator that converts the argument to a path object and validates
    its specified properties.

    A writable path may not not necessarily exist, it only needs to be able to be created.
    """

    def parse_path_argument(value: str) -> Path:
        try:
            path = Path(value)

            if resolve:
                path = path.resolve()

            path_exists = path.exists()

            if exists and not path_exists:
                raise argparse.ArgumentTypeError(f"{value!r} does not exist")

            if readable:
                if path.is_dir():
                    # A directory should be both traversable and readable.
                    mode = os.R_OK | os.X_OK
                else:
                    # A file only needs to be readable.
                    mode = os.R_OK

                if not os.access(path, mode):
                    raise argparse.ArgumentTypeError(f"{value!r} is not readable")

            if writable:
                target = path

                # Get the nearest existing ancestor when the path is missing.
                if not path_exists:
                    while not target.exists() and not target.is_symlink():
                        parent = target.parent
                        if parent == target:
                            raise argparse.ArgumentTypeError(f"{value!r} has no existing ancestor directory")
                        target = parent

                    if not target.is_dir():
                        raise argparse.ArgumentTypeError(f"{value!r} has a non-directory ancestor: {target}")

                if target.is_dir():
                    # A directory should be both traversable and writable.
                    mode = os.W_OK | os.X_OK
                else:
                    # A file only needs to be writable.
                    mode = os.W_OK

                if not os.access(target, mode):
                    raise argparse.ArgumentTypeError(f"{value!r} is not writable")

            if path_exists and is_dir and not path.is_dir():
                raise argparse.ArgumentTypeError(f"{value!r} is not a directory")

            if path_exists and is_file and not path.is_file():
                raise argparse.ArgumentTypeError(f"{value!r} is not a file")

            return path

        except (OSError, RuntimeError, ValueError) as error:
            raise argparse.ArgumentTypeError(f"Invalid path {value!r}: {error}") from error

    return parse_path_argument
