import re
from datetime import date
from typing import Callable
from urllib.parse import urlparse

import requests


class AgeGateError(RuntimeError):
    pass


class SteamAgeGate:
    def __init__(
        self,
        session: requests.Session,
        headers: dict[str, str],
        timeout_seconds: int,
        prompt: Callable[[str], str] = input,
    ):
        self.session = session
        self.headers = headers
        self.timeout_seconds = timeout_seconds
        self.prompt = prompt

    @staticmethod
    def app_id_from_url(url: str) -> int | None:
        match = re.search(r"/app/(\d+)(?:/|$)", urlparse(url).path)
        return int(match.group(1)) if match else None

    @staticmethod
    def is_age_check_redirect(response: requests.Response | None) -> bool:
        if response is None:
            return False

        urls = [item.url for item in getattr(response, "history", [])]
        urls.append(response.url)
        return any("/agecheck/app/" in urlparse(url).path for url in urls)

    def confirm(self, app_id: int) -> None:
        while True:
            value = self.prompt(
                f"Steam requires age confirmation for app {app_id}. "
                "Enter your date of birth (YYYY-MM-DD): "
            ).strip()
            try:
                birth_date = date.fromisoformat(value)
            except ValueError:
                print("Invalid date. Use YYYY-MM-DD.")
                continue

            if birth_date > date.today():
                print("Date of birth cannot be in the future.")
                continue
            break

        url = f"https://store.steampowered.com/agecheckset/app/{app_id}/"
        try:
            response = self.session.post(
                url,
                data={
                    "ageDay": str(birth_date.day),
                    "ageMonth": birth_date.strftime("%B"),
                    "ageYear": str(birth_date.year),
                },
                headers=self.headers,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException as error:
            raise AgeGateError("Steam age confirmation request failed.") from error

        if "/agecheck/" in urlparse(response.url).path:
            raise AgeGateError(
                "Steam did not accept the age confirmation for this app."
            )