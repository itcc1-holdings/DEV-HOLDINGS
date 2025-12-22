from odoo.tools.config import config as odoo_config


class _Config(object):
    def __init__(self) -> None:
        self._cl: dict[str, any] = odoo_config.misc.get("cloudlink", {})

    def _get_int(self, key: str, default: int):
        value = self._cl.get(key, default)
        try:
            return int(value)
        except ValueError:
            return default

    def _get_bool(self, key: str, default: bool):
        value = self._cl.get(key, default)
        if isinstance(value, bool):
            return value
        if value in ["True", "true", 1, "1"]:
            return True
        if value in ["False", "false", 0, "0"]:
            return False

        return default

    @property
    def show_thumbnails(self) -> bool:
        return self._get_bool("show_thumbnails", False)

    @property
    def refresh_attachments(self) -> int:
        return self._get_int("refresh_attachments", 30)


config = _Config()
