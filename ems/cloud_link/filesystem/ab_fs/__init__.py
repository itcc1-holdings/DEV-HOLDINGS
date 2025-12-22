from fs.mountfs import MountFS
from fs.osfs import OSFS
from fs.base import FS
from fs.path import abspath, normpath
from fs.subfs import SubFS
import pathlib

if __name__ == "__main__":
    home = OSFS("~")
    workspace = OSFS("~/workspace")

    combined_fs = MountFS()
    combined_fs.mount("home", home)
    combined_fs.mount("foo/bar/workspace", workspace)
    print(combined_fs.listdir("/"))


AliasSrc = tuple[FS, str]


class AliasFS(MountFS):
    _meta = {
        "virtual": True,
        "read_only": False,
        "unicode_paths": True,
        "case_insensitive": False,
        "invalid_path_chars": "\0",
    }

    def __init__(self, auto_close: bool = True):
        super(AliasFS, self).__init__(auto_close=auto_close)
        self.files: dict[str, str] = {}

    def __repr__(self) -> str:
        return "VirtualDirFS(auto_close={!r})".format(self.auto_close)

    def __str__(self) -> str:
        return "<virtualdirfs>"

    def alias(self, src: AliasSrc, name: str | None = None):
        fs, path = src
        p = pathlib.Path(path)

        if name is None:
            name = p.name
        name = abspath(normpath(name))

        if len(pathlib.Path(name).parts) > 2:
            raise ValueError("name consits of multiple parts")
        if name in self.files:
            raise ValueError("alias already exists")

        path = abspath(normpath(path))
        if fs.isfile(path):
            self.files[name] = (fs, path)
        else:
            self.mount(name, SubFS(fs, path))

    def _delegate(self, path: str) -> tuple[FS, str]:
        """Get the delegate FS for a given path.

        Arguments:
            path (str): A path.

        Returns:
            (FS, str): a tuple of ``(<fs>, <path>)`` for an alias,
            or ``(None, None)`` if no alias exists on the
            given ``path``.

        """
        _path = abspath(normpath(path))

        if _path in self.files:
            fs, src = self.files[_path]
            _src = pathlib.Path(src)
            return SubFS(fs, _src.parent.as_posix()), _src.name

        return super(AliasFS, self)._delegate(path)

    def listdir(self, path: str) -> list[str]:
        self.check()
        _path = abspath(normpath(path))
        res = []
        if _path == "/":
            res += [path[1:] for path in self.files.keys()]
        return res + super(AliasFS, self).listdir(_path)
