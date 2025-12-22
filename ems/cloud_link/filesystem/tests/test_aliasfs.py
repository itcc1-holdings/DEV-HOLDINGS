import unittest
from fs.test import FSTestCases
from fs.memoryfs import MemoryFS
from fs.base import FS
from fs.subfs import SubFS
from ab_fs import AliasFS


def fill_fs(fs: FS, d: dict):
    for k, v in d.items():
        if v is None:
            fs.create(k)
        else:
            fs.makedir(k)
            fill_fs(SubFS(fs, k), v)


class TestAliasFSTestCases(FSTestCases, unittest.TestCase):
    """Test OSFS implementation."""

    def make_fs(self):
        fs = AliasFS()
        mem_fs = MemoryFS()
        fs.mount("/", mem_fs)
        return fs


class TestAliasFS(unittest.TestCase):
    """Test OSFS implementation."""

    def fs1(self) -> AliasFS:
        fs = AliasFS()
        self.assertEqual(fs.listdir("/"), [])
        m1 = MemoryFS()
        fill_fs(m1, {"dir": {"file.txt": None}})
        fs.alias((m1, "/"), "m1")
        fs.alias((m1, "/dir"))
        fs.alias((m1, "/dir"), "dir.alias")
        fs.alias((m1, "/dir/file.txt"))
        fs.alias((m1, "/dir/file.txt"), "file.alias.txt")
        return fs

    def test_getinfo(self):
        fs = self.fs1()

        self.assertEqual(fs.getinfo("file.txt"), fs.getinfo("file.alias.txt"))
        self.assertEqual(fs.getinfo("file.txt"), fs.getinfo("/dir/file.txt"))
        self.assertEqual(fs.getinfo("file.txt"), fs.getinfo("/dir.alias/file.txt"))
        self.assertEqual(fs.getinfo("file.txt"), fs.getinfo("/m1/dir/file.txt"))

        self.assertEqual(fs.getinfo("dir").is_dir, fs.getinfo("dir.alias").is_dir)
        self.assertEqual(fs.getinfo("/dir").is_dir, fs.getinfo("/m1/dir").is_dir)

    def test_listdir(self):
        fs = self.fs1()

        self.assertEqual(
            sorted(fs.listdir("/")),
            ["dir", "dir.alias", "file.alias.txt", "file.txt", "m1"],
        )
        self.assertEqual(
            sorted(fs.listdir(".")),
            ["dir", "dir.alias", "file.alias.txt", "file.txt", "m1"],
        )
        self.assertEqual(sorted(fs.listdir("/dir")), ["file.txt"])
        self.assertEqual(sorted(fs.listdir("/dir.alias")), ["file.txt"])
        self.assertEqual(sorted(fs.listdir("/m1/dir")), ["file.txt"])

    def test_makedir(self):
        fs = self.fs1()
        fs.makedir("/dir/foo")

        self.assertEqual(sorted(fs.listdir("/dir")), ["file.txt", "foo"])
        self.assertEqual(sorted(fs.listdir("/dir.alias")), ["file.txt", "foo"])
        self.assertEqual(sorted(fs.listdir("/m1/dir")), ["file.txt", "foo"])

    def test_openbin(self):
        fs = self.fs1()
        with fs.openbin("file.txt", "w") as f:
            f.write("foo".encode())

        for path in ["file.txt", "file.alias.txt", "dir/file.txt"]:
            f = fs.openbin(path)
            self.assertEqual(f.read().decode(), "foo")
            f.close()


if __name__ == "__main__":
    unittest.main()
