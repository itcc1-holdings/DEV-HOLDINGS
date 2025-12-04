# -*- coding: utf-8 -*-
import logging
import time
from datetime import datetime
from odoo import api, models, _
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


class MicrosoftGraphService(models.AbstractModel):
    _name = "microsoft.graph.service"

    _description = "Microsoft Graph Service (Base)"

    # Dependency inversion: services depend on this base and the credentials provider
    def _get_credentials(self):
        return self.env["microsoft.client.credentials"].get_active_configuration()

    def _graph(
        self, endpoint, method="GET", data=None, params=None, prebuilt_url=False
    ):
        creds = self._get_credentials()
        return creds.call_graph_api(
            endpoint, method=method, data=data, params=params, prebuilt_url=prebuilt_url
        )

    def _user_graph(
        self, user_identifier, endpoint_suffix, method="GET", data=None, params=None
    ):
        endpoint_suffix = endpoint_suffix.lstrip("/")
        return self._graph(
            f"/users/{user_identifier}/{endpoint_suffix}",
            method=method,
            data=data,
            params=params,
        )

    def _retryable(self, func, *, retries=2, delay=2, on_retry=None):
        last = None
        for attempt in range(retries + 1):
            try:
                return func()
            except Exception as e:
                last = e
                if attempt >= retries:
                    break
                if callable(on_retry):
                    try:
                        on_retry(attempt, e)
                    except Exception:
                        pass
                time.sleep(delay)
        raise last

    def _extract_skiptoken(self, next_link):
        if not next_link:
            return None
        try:
            import urllib.parse

            parsed = urllib.parse.urlparse(next_link)
            q = urllib.parse.parse_qs(parsed.query)
            return q.get("$skiptoken", [None])[0]
        except Exception:
            return None

    @staticmethod
    def _parse_ms_datetime(date_str) -> dict:
        """Convert Odoo datetime to MS Graph ISO 8601 format with UTC timezone"""
        if not date_str:
            return {}
        return {
            "dateTime": date_str.strftime("%Y-%m-%dT%H:%M:%S"),
            "timeZone": "UTC",
        }

    @staticmethod
    def _parse_from_ms_datetime(date_str):
        """Parse MS Graph ISO 8601 datetime string to Odoo datetime"""
        if not date_str:
            return None
        try:
            # Example format: 2023-10-05T14:48:00Z or 2023-10-05T14:48:00+00:00
            if date_str.endswith("Z"):
                date_str = date_str[:-1] + "+00:00"
            return datetime.fromisoformat(date_str).replace(tzinfo=None)
        except ValueError:
            _logger.warning("Failed to parse datetime from MS: %s", date_str)
            return None
