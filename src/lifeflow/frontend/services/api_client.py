"""HTTP client for communicating with the LifeFlow backend."""

import httpx

from lifeflow.frontend.config import API_BASE_URL


class APIClient:
    """Client for interacting with LifeFlow REST APIs."""

    def __init__(self) -> None:
        self.base_url = API_BASE_URL

    def get(self, endpoint: str, params: dict | None = None) -> dict:
        """Send a GET request to the backend with optional query parameters."""

        response = httpx.get(
            f"{self.base_url}{endpoint}",
            params=params,
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()

    def post(self, endpoint: str, data: dict) -> dict:
        """Send a POST request to the backend."""

        response = httpx.post(
            f"{self.base_url}{endpoint}",
            json=data,
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()

    def put(self, endpoint: str, data: dict) -> dict:
        """Send a PUT request to the backend."""

        response = httpx.put(
            f"{self.base_url}{endpoint}",
            json=data,
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()

    def delete(self, endpoint: str) -> dict:
        """Send a DELETE request to the backend."""

        response = httpx.delete(
            f"{self.base_url}{endpoint}",
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()

    def patch(self, endpoint: str, data: dict) -> dict:
        """Send a PATCH request to the LifeFlow backend."""

        response = httpx.patch(
            f"{self.base_url}{endpoint}",
            json=data,
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()


api_client = APIClient()
