import time
from typing import Any, Dict, Optional

import requests

from AgeGate import AgeGateError, SteamAgeGate
from Config import Config


class Client:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.session = requests.Session()
        self.age_gate = SteamAgeGate(
            self.session,
            self._headers(),
            cfg.timeout_seconds,
        )

    @staticmethod
    def _headers() -> Dict[str, str]:
        return {
            "User-Agent": "Mozilla/5.0 (SteamDataCollector/2.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def get(self, url: str, params: Dict[str, Any] | None = None) -> requests.Response:
        headers = self._headers()
        last_error: Optional[Exception] = None
        age_confirmation_attempted = False

        for attempt in range(1, self.cfg.max_retries + 1):
            try:
                response = self.session.get(
                    url,
                    params=params or {},
                    headers=headers,
                    timeout=self.cfg.timeout_seconds,
                )
                response.raise_for_status()
                return response
            except requests.TooManyRedirects as error:
                app_id = self.age_gate.app_id_from_url(url)
                if (
                    not age_confirmation_attempted
                    and app_id is not None
                    and self.age_gate.is_age_check_redirect(error.response)
                ):
                    age_confirmation_attempted = True
                    self.age_gate.confirm(app_id)
                    continue
                raise AgeGateError(
                    f"Steam kept redirecting while requesting {url}."
                ) from error
            except AgeGateError:
                raise
            except Exception as e:
                last_error = e
                backoff = self.cfg.sleep_seconds * (2 ** (attempt - 1))
                print(f"Retry {attempt}/{self.cfg.max_retries}: {e}")
                time.sleep(backoff)

        raise RuntimeError(last_error)
