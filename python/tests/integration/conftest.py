import subprocess

import pytest


@pytest.fixture(scope='session', autouse=True)
def prepare_test_dataset_dir() -> None:
    """
    Create a writable directory copy with symlinks to the original read-only test files.
    """

    subprocess.run(['cp', '-rsT', '/data-loris', '/data/loris'], check=True)
