"""Wrapper for interacting with the Volkszahler API."""

import asyncio
import logging
from urllib.parse import urlencode

import aiohttp

from . import exceptions

_LOGGER = logging.getLogger(__name__)
_RESOURCE = "{schema}://{host}:{port}/middleware.php/data/{uuid}.json"
_RESOURCE_NO_MIDDLEWARE = "{schema}://{host}:{port}/data/{uuid}.json"


class Volkszaehler(object):
    """A class for handling the data retrieval."""

    def __init__(
        self,
        session,
        uuid,
        host="localhost",
        port=80,
        tls=False,
        param_from="",
        param_to="",
        middleware=True,
        options="",
    ):
        """Initialize the connection to the API."""
        self._session = session

        if middleware:
            self.url = _RESOURCE.format(
                schema="https" if tls else "http", host=host, port=port, uuid=uuid
            )
        else:
            self.url = _RESOURCE_NO_MIDDLEWARE.format(
                schema="https" if tls else "http", host=host, port=port, uuid=uuid
            )

        self.data = {}
        self.average = self.max = self.min = self.consumption = None
        self.tuples = []

        params = {}
        if param_from:
            params["from"] = param_from
        if param_to:
            params["to"] = param_to
        if options:
            params["options"] = options
        if params:
            self.url += "?" + urlencode(params)

    async def get_data(self):
        """Retrieve the data."""
        try:
            timeout = aiohttp.ClientTimeout(total=5)
            response = await self._session.get(self.url, timeout=timeout)

            _LOGGER.debug("Response from Volkszaehler API: %s", response.status)
            self.data = await response.json()
            _LOGGER.debug(self.data)
        except (asyncio.TimeoutError, aiohttp.ClientError):
            _LOGGER.error("Can not load data from Volkszaehler API")
            self.data = None
            raise exceptions.VolkszaehlerApiConnectionError()

        response_data = self.data["data"]
        self.average = response_data.get("average")
        self.max = (response_data.get("max") or [None, None])[1]
        self.min = (response_data.get("min") or [None, None])[1]
        self.consumption = response_data.get("consumption")
        self.tuples = response_data["tuples"]
        self.last = self.tuples[-1][1] if self.tuples else None
