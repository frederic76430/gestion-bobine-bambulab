"""Write access to the Bambu cloud Filament Manager, the spool list of Bambu Studio and Bambu Handy.

The API is unofficial and may change without notice. The endpoints and payloads follow
ha-bambu-filaments by Timmes123 (MIT licence): https://github.com/Timmes123/ha-bambu-filaments

No login of our own: the token is the one ha-bambulab keeps for a printer connected through the
Bambu cloud. All methods block and must run in an executor.
"""

from __future__ import annotations

from typing import Any

TIMEOUT = 20
PAGE_SIZE = 100
MAX_PAGES = 50  # 5000 spools: a broken answer can never loop forever


class CloudError(Exception):
    """The Bambu cloud did not do what was asked."""


class CloudAuthError(CloudError):
    """The token of ha-bambulab was refused (expired)."""


class CloudClient:
    """Minimal client for the spool endpoints of the Filament Manager."""

    def __init__(self, region: str | None, token: str) -> None:
        china = str(region or "").strip().lower() in ("china", "cn")
        self.api = "https://api.bambulab.cn" if china else "https://api.bambulab.com"
        self.token = token

    def _request(self, method: str, path: str, body: dict | None = None) -> Any:
        try:
            # api.bambulab.com is behind Cloudflare: plain requests are blocked, a browser-like
            # TLS fingerprint passes. ha-bambulab needs curl_cffi too, so it is installed with it.
            from curl_cffi import requests as curl_requests  # noqa: PLC0415
        except ImportError as err:
            raise CloudError("curl_cffi is not installed") from err
        try:
            response = getattr(curl_requests, method)(
                self.api + path,
                headers={"Authorization": f"Bearer {self.token}"},
                json=body,
                timeout=TIMEOUT,
                impersonate="chrome",
            )
        except Exception as err:  # noqa: BLE001 - any network failure is a cloud error
            raise CloudError(f"connection failed: {err}") from err
        if response.status_code == 401:
            raise CloudAuthError("token refused (HTTP 401)")
        if response.status_code in (403, 429) and "cloudflare" in response.text.lower():
            raise CloudError(f"blocked by Cloudflare (HTTP {response.status_code})")
        if response.status_code != 200:
            raise CloudError(f"HTTP {response.status_code}")
        if not response.content:
            return None
        try:
            return response.json()
        except Exception as err:  # noqa: BLE001
            raise CloudError("the answer is not JSON") from err

    def get_spools(self) -> list[dict[str, Any]]:
        """Every spool of the Filament Manager."""
        out: list[dict[str, Any]] = []
        offset = 0
        for _ in range(MAX_PAGES):
            data = self._request("get", f"/v1/design-user-service/my/filament/v2?offset={offset}&limit={PAGE_SIZE}") or {}
            hits = [h for h in (data.get("hits") or []) if isinstance(h, dict)]
            out.extend(hits)
            offset += len(hits)
            total = data.get("total")
            if not hits or not isinstance(total, int) or offset >= total:
                break
        return out

    def get_catalog(self) -> list[dict[str, Any]]:
        """The slicer profiles a spool can be linked to (filamentVendor, filamentType, filamentName, filamentId)."""
        data = self._request("get", "/v1/design-user-service/filament/config") or {}
        return [e for e in (data.get("filamentSettings") or []) if isinstance(e, dict) and e.get("filamentId")]

    def create_spool(self, payload: dict[str, Any]) -> None:
        """Create one spool. The answer is empty: read the spools again to find it."""
        self._request("post", "/v1/design-user-service/my/filament/v2", payload)

    def update_spool(self, payload: dict[str, Any]) -> None:
        """Change some fields of one spool. The payload needs id and filamentName."""
        self._request("put", "/v1/design-user-service/my/filament/v2", payload)

    def slot_mappings_sync(self, dev_id: str, mappings: list[dict[str, Any]]) -> None:
        """Which spool Bambu Studio shows in AMS slots: {amsSn, slotId, amsId, amsType, spoolId}
        (spoolId None frees the slot). Other slots are left alone."""
        self._request("post", "/v1/design-user-service/my/filament/v2/slot-mappings/sync", {"devId": dev_id, "mappings": mappings})
