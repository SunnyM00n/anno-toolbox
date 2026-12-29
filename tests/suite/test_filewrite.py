"""A write Windows refuses as error 22 names its likely cause; every other error is left as it is."""

from __future__ import annotations

import errno

import pytest

from annotoolbox.suite import filewrite


def test_a_failed_truncate_names_the_likely_cause(monkeypatch, tmp_path):
    def refuse(path, data, is_synchronous=True):
        raise OSError(errno.EINVAL, "Invalid argument")

    monkeypatch.setattr(filewrite, "write_atomic", refuse)
    with pytest.raises(OSError, match="virus scanner") as caught:
        filewrite.write_checked(tmp_path / "a.json", b"{}")
    assert caught.value.errno == errno.EINVAL


def test_other_write_errors_are_left_as_they_are(monkeypatch, tmp_path):
    def refuse(path, data, is_synchronous=True):
        raise PermissionError(errno.EACCES, "denied")

    monkeypatch.setattr(filewrite, "write_atomic", refuse)
    with pytest.raises(PermissionError, match="denied") as caught:
        filewrite.write_checked(tmp_path / "a.json", b"{}")
    assert "virus" not in str(caught.value)


def test_explain_adds_the_cause_to_error_22_only():
    assert "virus scanner" in filewrite.explain(OSError(errno.EINVAL, "Invalid argument"))
    assert "virus" not in filewrite.explain(OSError(errno.ENOENT, "gone"))


def test_write_checked_writes_the_file(tmp_path):
    filewrite.write_checked(tmp_path / "sub" / "a.json", b"{}")
    assert (tmp_path / "sub" / "a.json").read_bytes() == b"{}"
