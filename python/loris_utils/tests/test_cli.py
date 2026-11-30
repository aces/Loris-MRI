import argparse
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from loris_utils.cli import cli_int_argument, cli_path_argument


@pytest.mark.parametrize('value', ['-3', '0', '2'])
def test_unbounded_integer(value: str):
    assert cli_int_argument()(value) == int(value)


@pytest.mark.parametrize('value', ['-1', '0', '4'])
def test_integer_bounds_are_inclusive(value: str):
    assert cli_int_argument(min=-1, max=4)(value) == int(value)


@pytest.mark.parametrize('value', ['', 'abc', '1.5'])
def test_invalid_integer(value: str):
    with pytest.raises(argparse.ArgumentTypeError, match='not an integer'):
        cli_int_argument()(value)


def test_integer_outside_bounds():
    with pytest.raises(argparse.ArgumentTypeError, match='at least 2'):
        cli_int_argument(min=2)('1')
    with pytest.raises(argparse.ArgumentTypeError, match='at most 4'):
        cli_int_argument(max=4)('5')


def test_argparse_reports_integer_bound(capsys: pytest.CaptureFixture[str]):
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=cli_int_argument(min=1))
    with pytest.raises(SystemExit) as error:
        parser.parse_args(['--count', '0'])
    assert error.value.code == 2
    assert "argument --count: 0 must be at least 1" in capsys.readouterr().err


def test_relative_path_is_preserved_unless_resolution_requested(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    assert cli_path_argument()('output') == Path('output')
    assert cli_path_argument(resolve=True)('output') == tmp_path / 'output'


def test_resolution_follows_symlinks(tmp_path: Path):
    target = tmp_path / 'target'
    target.mkdir()
    link = tmp_path / 'link'
    link.symlink_to(target, target_is_directory=True)
    assert cli_path_argument(is_dir=True)(str(link)) == link
    assert cli_path_argument(resolve=True, is_dir=True)(str(link)) == target


def test_existing_file_and_directory(tmp_path: Path):
    file = tmp_path / 'input'
    file.touch()
    assert cli_path_argument(exists=True)(str(file)) == file
    assert cli_path_argument(readable=True, is_file=True)(str(file)) == file
    assert cli_path_argument(readable=True, is_dir=True)(str(tmp_path)) == tmp_path
    with pytest.raises(argparse.ArgumentTypeError, match='not a directory'):
        cli_path_argument(is_dir=True)(str(file))
    with pytest.raises(argparse.ArgumentTypeError, match='not a file'):
        cli_path_argument(is_file=True)(str(tmp_path))


def test_existence_is_explicit(tmp_path: Path):
    missing = str(tmp_path / 'missing')
    assert cli_path_argument(is_dir=True)(missing) == Path(missing)
    assert cli_path_argument(is_file=True)(missing) == Path(missing)
    with pytest.raises(argparse.ArgumentTypeError, match='does not exist'):
        cli_path_argument(exists=True)(missing)
    with pytest.raises(argparse.ArgumentTypeError, match='not readable'):
        cli_path_argument(readable=True)(missing)


def test_broken_symlink_is_missing(tmp_path: Path):
    link = tmp_path / 'broken'
    link.symlink_to(tmp_path / 'missing')
    with pytest.raises(argparse.ArgumentTypeError, match='does not exist'):
        cli_path_argument(exists=True)(str(link))


def test_readability_requires_directory_search_permission(tmp_path: Path):
    # Mock access so this test also works when run as root.
    with patch('loris_utils.cli.os.access', return_value=False) as access:
        with pytest.raises(argparse.ArgumentTypeError, match='not readable'):
            cli_path_argument(readable=True)(str(tmp_path))
        access.assert_called_once_with(tmp_path, os.R_OK | os.X_OK)

    file = tmp_path / 'input'
    file.touch()
    with patch('loris_utils.cli.os.access', return_value=False) as access:
        with pytest.raises(argparse.ArgumentTypeError, match='not readable'):
            cli_path_argument(readable=True)(str(file))
        access.assert_called_once_with(file, os.R_OK)


@pytest.mark.parametrize('error', [PermissionError('denied'), RuntimeError('symlink loop'), ValueError('invalid')])
def test_resolution_errors_are_argument_errors(error: Exception):
    with patch.object(Path, 'resolve', side_effect=error):
        with pytest.raises(argparse.ArgumentTypeError, match='Invalid path'):
            cli_path_argument(resolve=True)('input')


def test_argparse_reports_argument_and_path(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=cli_path_argument(exists=True, is_dir=True))
    missing = str(tmp_path / 'missing')
    with pytest.raises(SystemExit) as error:
        parser.parse_args(['--source', missing])
    assert error.value.code == 2
    message = capsys.readouterr().err
    assert 'argument --source:' in message
    assert missing in message
    assert 'does not exist' in message


def test_writable_existing_directory_requires_search_permission(tmp_path: Path):
    with patch('loris_utils.cli.os.access', return_value=True) as access:
        assert cli_path_argument(writable=True, is_dir=True)(str(tmp_path)) == tmp_path
        access.assert_called_once_with(tmp_path, os.W_OK | os.X_OK)
    with patch('loris_utils.cli.os.access', return_value=False):
        with pytest.raises(argparse.ArgumentTypeError, match='not writable'):
            cli_path_argument(writable=True, is_dir=True)(str(tmp_path))


def test_writable_existing_file(tmp_path: Path):
    file = tmp_path / 'output'
    file.touch()
    with patch('loris_utils.cli.os.access', return_value=True) as access:
        assert cli_path_argument(writable=True, is_file=True)(str(file)) == file
        access.assert_called_once_with(file, os.W_OK)
    with patch('loris_utils.cli.os.access', return_value=False):
        with pytest.raises(argparse.ArgumentTypeError, match='not writable'):
            cli_path_argument(writable=True, is_file=True)(str(file))


def test_writable_missing_path_checks_nearest_existing_ancestor(tmp_path: Path):
    parent = tmp_path / 'parent'
    parent.mkdir()
    output = parent / 'new' / 'dataset.ds'
    with patch('loris_utils.cli.os.access', return_value=True) as access:
        assert cli_path_argument(writable=True, is_dir=True)(str(output)) == output
        access.assert_called_once_with(parent, os.W_OK | os.X_OK)
    assert not output.parent.exists()

    with patch('loris_utils.cli.os.access', return_value=False):
        with pytest.raises(argparse.ArgumentTypeError, match='not writable'):
            cli_path_argument(writable=True, is_dir=True)(str(output))


def test_writable_relative_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    with patch('loris_utils.cli.os.access', return_value=True) as access:
        assert cli_path_argument(writable=True, is_dir=True)('new/output') == Path('new/output')
        access.assert_called_once_with(Path('.'), os.W_OK | os.X_OK)


def test_output_cannot_have_file_as_ancestor(tmp_path: Path):
    file = tmp_path / 'file'
    file.touch()
    with pytest.raises(argparse.ArgumentTypeError, match='non-directory ancestor'):
        cli_path_argument(writable=True, is_dir=True)(str(file / 'new' / 'output.ds'))


def test_writable_does_not_override_existence_or_type(tmp_path: Path):
    with pytest.raises(argparse.ArgumentTypeError, match='does not exist'):
        cli_path_argument(exists=True, writable=True, is_dir=True)(str(tmp_path / 'missing'))
    file = tmp_path / 'file'
    file.touch()
    with pytest.raises(argparse.ArgumentTypeError, match='not a directory'):
        cli_path_argument(writable=True, is_dir=True)(str(file))
    with pytest.raises(argparse.ArgumentTypeError, match='not a file'):
        cli_path_argument(writable=True, is_file=True)(str(tmp_path))
