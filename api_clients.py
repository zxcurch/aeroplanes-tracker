"""Модуль для взаимодействия с внешними API Nominatim и OpenSky Network."""

import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import requests


class BaseAPIClient(ABC):
    """Абстрактный базовый класс для работы с внешними API."""

    @abstractmethod
    def get_data(self, *args: Any, **kwargs: Any) -> Any:
        """Получить данные из внешнего API."""
        pass


class NominatimClient(BaseAPIClient):
    """Клиент для получения географических координат стран через API Nominatim."""

    BASE_URL = "https://nominatim.openstreetmap.org/search"

    def __init__(self) -> None:
        """Инициализация клиента с обязательным заголовком User-Agent."""
        self.headers = {"User-Agent": "StudentAeroplaneTracker/1.0"}

    def get_data(self, country_name: str) -> Optional[Dict[str, Any]]:
        """Получить граничные координаты (bounding box) для указанной страны."""
        params = {"country": country_name, "format": "json", "limit": 1}
        try:
            response = requests.get(
                self.BASE_URL, params=params, headers=self.headers, timeout=10
            )
            response.raise_for_status()
            data = response.json()
            if not data:
                return None

            bbox = data[0].get("boundingbox")
            return {
                "name": country_name,
                "lamin": float(bbox[0]),
                "lamax": float(bbox[1]),
                "lomin": float(bbox[2]),
                "lomax": float(bbox[3]),
            }
        except (requests.RequestException, ValueError, IndexError) as error:
            print(f"Ошибка при получении координат для {country_name}: {error}")
            return None
        finally:
            time.sleep(1.1)


class OpenSkyClient(BaseAPIClient):
    """Клиент для получения данных о самолетах в воздухе через OpenSky REST API."""

    BASE_URL = "https://opensky-network.org/api/states/all"

    def get_data(self, country_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Получить список самолетов в воздушном пространстве заданной страны."""
        params = {
            "lamin": country_data["lamin"],
            "lomin": country_data["lomin"],
            "lamax": country_data["lamax"],
            "lomax": country_data["lomax"],
        }
        try:
            response = requests.get(self.BASE_URL, params=params, timeout=15)
            response.raise_for_status()
            states = response.json().get("states") or []

            aeroplanes = []
            for state in states:
                callsign = state[1].strip() if state[1] else "UNKNOWN"
                velocity = float(state[9]) if state[9] is not None else 0.0
                altitude = float(state[7]) if state[7] is not None else 0.0
                aeroplanes.append(
                    {
                        "icao24": state[0],
                        "callsign": callsign,
                        "origin_country": state[2] or "Unknown",
                        "velocity": velocity,
                        "baro_altitude": altitude,
                    }
                )
            return aeroplanes
        except requests.RequestException as error:
            print(f"Ошибка при получении самолетов для {country_data['name']}: {error}")
            return []

