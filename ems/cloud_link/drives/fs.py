from fs.base import FS
from fs import path as fsp
from odoo import tools
from odoo import _
from fs.info import Info
from fs.enums import ResourceType, Seek
from fs.errors import ResourceNotFound, DirectoryExpected, FileExpected, Unsupported
from fs.permissions import Permissions
from fs.subfs import SubFS
from fs.mode import Mode
from typing import BinaryIO, Iterator
import io
import time
from .local import get_env
from collections import defaultdict
from operator import attrgetter
from munch import DefaultMunch
from datetime import datetime
from odoo.http import root
import os
from string import Formatter
from ..tools.config import config
from urllib.parse import urlparse, parse_qs
from ..errors import DriveNotFound


def is_placeholder(part: str):
    return part.startswith("{") and part.endswith("}")


Attachment = dict[str, any]

conflict_prefix = "(conflict "


class AttachmentFile(io.RawIOBase):
    def __init__(self, id: int, mode: str):
        self.id = id
        self._mode = Mode(mode)
        attachment = get_env()["ir.attachment"].search([("id", "=", id)])
        self._bytes_io = io.BytesIO(attachment.raw or b"")
        self.pos = 0

    @property
    def mode(self) -> str:
        return self._mode.to_platform_bin()

    def flush(self):
        pass

    def __iter__(self) -> Iterator[bytes]:
        self._bytes_io.seek(self.pos)
        for line in self._bytes_io:
            yield line

    def __next__(self) -> bytes:
        return next(self._bytes_io)

    def readline(self, size=None) -> bytes:
        if not self._mode.reading:
            raise IOError("File not open for reading")
        return self._bytes_io.readline(size)

    def readlines(self, hint: int = -1) -> list[bytes]:
        return self._bytes_io.readlines(hint)

    def read(self, size: int | None = None) -> bytes:
        return self._bytes_io.read(size)

    def readable(self):
        return self._mode.reading

    def seekable(self):
        return True

    def seek(self, pos, whence=Seek.set):
        self.pos = pos
        return self._bytes_io.seek(pos, int(whence))

    def tell(self) -> int:
        return self.pos

    def close(self):
        self._bytes_io.close()


class Match(object):
    def __init__(self, path: str, prefix: str, attachment: Attachment):
        self.path = path
        self.prefix = prefix
        self.attachment = attachment

    @property
    def exact_match(self) -> bool:
        return self.path == self.prefix

    @property
    def is_dir(self) -> bool:
        return self.path != fsp.join(self.prefix, self.next_part)

    @property
    def next_part(self) -> str | None:
        if self.exact_match:
            return None

        prefix = fsp.forcedir(self.prefix)
        return fsp.parts(self.path[len(prefix) :])[1]


_res_field = "res"


class PathFormatter(Formatter):
    def sanitize_value(self, value: any) -> str:
        if value is str:
            return value.replace("/", "_").replace(":", "_")
        return value

    def get_value(self, key, args, kwargs):
        value = super().get_value(key, args, kwargs)
        return self.sanitize_value(value)


class Rule(object):
    def __init__(self, path: str, domain: str):
        self.path = fsp.abspath(fsp.normpath(fsp.join(path, "{name}")))
        self.domain = domain
        self.parts = fsp.parts(self.path)

        fields, res_fields = self._parse_fields(self.parts)

        if len(res_fields) > 0:
            res_fields.add("id")
            fields.add("res_id")
            fields.add("res_model")

        self.fields = list(fields)
        self.res_fields = list(res_fields)

    def _parse_fields(self, parts: list[str]) -> tuple[set, set]:
        fields = set(
            ["file_size", "name", "id", "create_date", "write_date", "type", "url"]
        )
        res_fields = set()
        for part in parts:
            if not is_placeholder(part):
                continue
            field = part[1:-1]
            if field.startswith(_res_field + "."):
                res_field = field[len(_res_field) + 1 :]
                # res_fields.add(res_field.split(".")[0])
                res_fields.add(res_field)
            else:
                fields.add(field.split(".")[0])

        return fields, res_fields

    def validate(self, all_fields):
        # TODO: validate record fields
        for field in self.fields:
            if field not in all_fields:
                raise ValueError(f"Invalid field '{field}' on model 'ir.attachment'")

    def matches(self, path) -> list[Match]:
        matches = []

        parts = fsp.parts(path)
        if len(parts) > len(self.parts):
            return matches

        for i in range(len(parts)):
            if is_placeholder(self.parts[i]):
                # attachments need to be fetched to get matches
                break

            if parts[i] != self.parts[i]:
                # static part does not match
                return matches

        formatter = PathFormatter()
        attachemnts = self.get_attachments()
        for attachment in attachemnts:
            fpath: str = formatter.format(self.path, **attachment)
            remainder = fpath[len(path) :]
            enclosed = remainder == "" or remainder[0] == "/"
            if path == "/" or (fpath.startswith(path) and enclosed):
                matches.append(Match(fpath, path, attachment))

        return matches

    @staticmethod
    @tools.ormcache("cache_key")
    def _search_fields(model, cache_key, domain, fields: list[str]) -> dict:
        items = model.search_fetch(domain, [field.split(".")[0] for field in fields])

        res = []
        for item in items:
            root = {}
            for field in fields:
                basename = field.split(".")[-1]
                # create sub dicts for nested fields
                node = root
                for key in field.split(".")[:-1]:
                    if key not in node:
                        node[key] = {}
                    node = node[key]

                # read fields
                value = attrgetter(field)(item)
                node[basename] = value

            res.append(root)

        return res

    @staticmethod
    def _fetch_res_fields(env, cache_key, attachments: list[dict], fields) -> None:
        # gather all models and their resource ids
        model_ids = defaultdict(set)
        for attachment in attachments:
            res_model = attachment.get("res_model", None)
            res_id = attachment.get("res_id", None)
            if not res_model or not res_id:
                continue
            model_ids[res_model].add(res_id)

        # fetch all records
        records = defaultdict(dict)
        for res_model, res_ids in model_ids.items():
            if res_model not in env:
                continue
            res = Rule._search_fields(
                env[res_model], cache_key, [("id", "in", list(res_ids))], fields
            )
            for record in res:
                records[res_model][record["id"]] = DefaultMunch.fromDict(record)

        # assign record to attachment
        for attachment in attachments:
            res_model = attachment.get("res_model", None)
            res_id = attachment.get("res_id", None)

            attachment[_res_field] = records[res_model].get(res_id, None)

    @staticmethod
    def _get_attachments(env, cache_key, domain, fields, res_fields):
        attachemnts = Rule._search_fields(
            env["ir.attachment"], cache_key, domain, fields
        )

        if len(res_fields) > 0:
            Rule._fetch_res_fields(env, cache_key, attachemnts, res_fields)

        return attachemnts

    def get_attachments(self) -> list[dict]:
        # cache result for 60 seconds
        expires_in = config.refresh_attachments
        if expires_in > 0:
            t = int(time.time() / expires_in)
        else:
            t = int(time.time())

        return self._get_attachments(
            get_env(),
            f"{self.path}_{t}",
            self.domain,
            self.fields,
            self.res_fields,
        )


class DirEntry:
    def __init__(
        self, resource_type, path: str, matches: list[Match], conflict: int = 0
    ):
        self.resource_type = resource_type
        self.path = path
        self.matches = matches
        self.conflict = conflict

        now = datetime.now().timestamp()
        self.created = (
            matches[0].attachment["create_date"].timestamp()
            if len(matches) > 0
            else now
        )
        self.modified = (
            matches[0].attachment["write_date"].timestamp() if len(matches) > 0 else now
        )

    @property
    def is_dir(self) -> bool:
        return self.resource_type == ResourceType.directory

    @property
    def is_url_attachment(self) -> bool:
        if len(self.matches) == 0:
            return False
        if not isinstance(self.matches[0].attachment["url"], str):
            return False
        return "cl_link/?" in self.matches[0].attachment["url"]

    @property
    def static_path(self) -> str | None:
        if self.is_dir or len(self.matches) == 0:
            return None

        return root.get_static_file(self.matches[0].attachment["url"] or "")

    @property
    def name(self) -> str:
        basename = fsp.basename(self.path)
        if self.conflict:
            return f"{conflict_prefix} {self.conflict}) {basename}"
        return basename

    @property
    def size(self) -> int:
        if self.static_path:
            return os.stat(self.static_path).st_size
        if self.is_url_attachment:
            return None

        size = 0
        for m in self.matches:
            size += m.attachment["file_size"]
        return size

    def list(self) -> list[str]:
        dirs = set()
        files = set()
        for m in self.matches:
            next_part = m.next_part
            if m.is_dir:
                dirs.add(next_part)
                continue

            if next_part not in files:
                files.add(next_part)
                continue

            # resolve file conflict
            def new_name(i):
                return f"{conflict_prefix}{i}) {next_part}"

            i = 1
            while new_name(i) in files:
                i += 1
            files.add(new_name(i))

        return sorted(dirs) + sorted(files)

    def info(self, namespaces=None) -> Info:
        info = {"basic": {"name": self.name, "is_dir": self.is_dir}}
        if "details" in namespaces:
            info["details"] = {
                "_write": ["accessed", "modified"],
                "type": int(self.resource_type),
                "size": self.size,
                "accessed": self.modified,
                "modified": self.modified,
                "created": self.created,
            }
        return Info(info)

    def get_file(self, mode: str) -> BinaryIO:
        if self.is_dir:
            raise FileExpected(self.path)
        if self.is_url_attachment:
            return self.open_url_attachment(self.matches[0].attachment["url"], mode)
        if self.static_path:
            return open(self.static_path, mode="rb")
        return AttachmentFile(self.matches[0].attachment["id"], mode)

    def open_url_attachment(self, url: str, mode: str) -> BinaryIO:
        parsed_url = urlparse(url)
        query = parse_qs(parsed_url.query)
        drive_id = int(query.get("drive")[0])
        [adapter, path] = query.get("path")[0].split(":/")
        drives = get_env()["cl_link.drive"].search(
            [("id", "=", drive_id), ("active", "=", True), ("error", "=", "")]
        )

        if len(drives) == 0:
            raise DriveNotFound(_("Drive '%s' not found", adapter or drive_id))

        fs: FS = drives[0].fs()
        return fs.openbin(path, mode)

    def __contains__(self, name: str) -> bool:
        return name in self.list()


class AttachmentFS(FS):
    _meta = {
        "virtual": True,
        "read_only": True,
        "unicode_paths": True,
        "case_insensitive": False,
        "invalid_path_chars": "\0",
    }

    def __init__(self):
        self._meta = self._meta.copy()
        self.rules: dict[str, Rule] = {}
        super(AttachmentFS, self).__init__()

    def validate(self):
        all_fields = get_env()["ir.attachment"].fields_get()
        for rule in self.rules.values():
            rule.validate(all_fields)

    def add(self, path: str, domain: str):
        self.rules[path] = Rule(path, domain)

    def remove(self, path: str):
        if path in self.rules:
            del self.rules[path]

    def _get_entry(self, path: str) -> DirEntry | None:
        # construct origianl path, if a conflict is detected
        i = 0
        name = fsp.basename(path)
        if name.startswith(conflict_prefix):
            i = int(name[len(conflict_prefix) : name.index(")")])
            original_name = name[name.index(")") + 2 :]
            path = fsp.join(fsp.dirname(path), original_name)

        matches: list[Match] = []
        for rule in self.rules.values():
            matches += rule.matches(path)
        if len(matches) > i and matches[i].exact_match:
            return DirEntry(ResourceType.file, path, [matches[i]], conflict=i)
        return DirEntry(ResourceType.directory, path, matches)

    def getinfo(self, path: str, namespaces=None) -> Info:
        _path = fsp.abspath(fsp.normpath(path))
        entry = self._get_entry(_path)
        if entry is None:
            raise ResourceNotFound(path)
        return entry.info(namespaces or [])

    def listdir(self, path: str) -> list[str]:
        self.check()
        _path = fsp.abspath(fsp.normpath(path))

        entry = self._get_entry(_path)
        if entry is None:
            raise ResourceNotFound(path)
        if not entry.is_dir:
            raise DirectoryExpected(path)
        return entry.list()

    def makedir(
        self, path: str, permissions: Permissions | None = None, recreate: bool = False
    ) -> SubFS:
        raise ("unimplemented")

    def openbin(
        self, path: str, mode: str = "r", buffering: int = -1, **options
    ) -> BinaryIO:
        # CREDIT: MemoryFS.openbin
        _mode = Mode(mode)
        _mode.validate_bin()
        _path = self.validatepath(path)
        dir_path, file_name = fsp.split(_path)

        if not file_name:
            raise FileExpected(path)

        parent_dir_entry = self._get_entry(dir_path)
        if parent_dir_entry is None or not parent_dir_entry.is_dir:
            raise ResourceNotFound(path)

        if _mode.create:
            raise Unsupported("new file")
            # if file_name not in parent_dir_entry:
            #     file_dir_entry = self._make_dir_entry(ResourceType.file, file_name)
            #     parent_dir_entry.set_entry(file_name, file_dir_entry)
            # else:
            #     file_dir_entry = self._get_dir_entry(_path)  # type: ignore
            #     if _mode.exclusive:
            #         raise FileExists(path)

            # if file_dir_entry.is_dir:
            #     raise FileExpected(path)

            # mem_file = AttachmentFile(
            #     path=_path, memory_fs=self, mode=mode, dir_entry=file_dir_entry
            # )

            # file_dir_entry.add_open_file(mem_file)
            # return mem_file  # type: ignore

        file_dir_entry = self._get_entry(_path)
        return file_dir_entry.get_file(mode)

    def removedir(self, path: str) -> None:
        raise ("unimplemented")

    def setinfo(self, path: str, info) -> None:
        raise ("unimplemented")
