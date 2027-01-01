import pytest

from scripts import setup_model


class FakeSibling:
    def __init__(self, rfilename, size):
        self.rfilename = rfilename
        self.size = size


class FakeInfo:
    def __init__(self, siblings):
        self.siblings = siblings


class FakeApi:
    def __init__(self, siblings):
        self._siblings = siblings

    def model_info(self, repo_id, files_metadata=False):
        return FakeInfo(self._siblings)


def test_check_remote_size_finds_file():
    api = FakeApi([FakeSibling("a.gguf", 12), FakeSibling("b.gguf", 34)])
    assert setup_model.check_remote_size("owner/repo", "b.gguf", api) == 34


def test_check_remote_size_missing_file():
    api = FakeApi([FakeSibling("a.gguf", 12)])
    with pytest.raises(FileNotFoundError):
        setup_model.check_remote_size("owner/repo", "absent.gguf", api)


def test_check_remote_size_unknown_size():
    api = FakeApi([FakeSibling("a.gguf", None)])
    with pytest.raises(FileNotFoundError):
        setup_model.check_remote_size("owner/repo", "a.gguf", api)
