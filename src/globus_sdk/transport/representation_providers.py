from __future__ import annotations

import enum
import typing as t
import uuid
from collections import deque

from globus_sdk._missing import MISSING, filter_missing

if t.TYPE_CHECKING:
    import requests


class RequestsRepresentationProvider:
    """
    A ``RequestsRepresentationProvider`` defines transformations of data to and from
    ``requests`` datatypes, for a given representation of the data -- primarily the
    media type.

    Providers must have two methods:

    - ``encode()`` takes input parameters and outputs a requests.Requests object

    - ``decode_body()`` takes a requests.Response object and reads the body
    """

    def encode(
        self,
        method: str,
        url: str,
        params: dict[str, t.Any] | None,
        data: t.Any,
        headers: dict[str, str],
    ) -> requests.Request:
        """
        Formulate a ``requests.Request``, defaulting to plain-text for the body.

        :param method: the HTTP method name
        :param url: the full URL for the request
        :param params: query parameters, as a dict
        :param data: the body, as a type which this provider can encode
        :param headers: HTTP headers, as a dict
        """
        import requests

        return requests.Request(
            method,
            url,
            data=self._prepare_data(data),
            params=self._prepare_params(params),
            headers=self._prepare_headers(headers),
        )

    def decode_body(self, response: requests.Response) -> t.Any:
        """
        Read a response as text.

        :param response: the ``requests.Response`` to read
        """
        return response.text

    def _format_primitive(self, value: t.Any) -> t.Any:
        """
        Transformations for primitive values (e.g. stringifiable items) for query
        params, headers, and body elements.

        Transforms data as follows:

            x: UUID -> str(x)
            x: Enum -> x.value
            x: _    -> x
        """
        if isinstance(value, uuid.UUID):
            return str(value)
        if isinstance(value, enum.Enum):
            return value.value
        return value

    def _prepare_params(
        self, params: dict[str, t.Any] | None
    ) -> dict[str, t.Any] | None:
        """
        Prepare the query params for a request.

        Filters out MISSING and formats primitives.
        """
        if params is None:
            return None
        return filter_missing({k: self._format_primitive(v) for k, v in params.items()})

    def _prepare_headers(
        self, headers: dict[str, t.Any] | None
    ) -> dict[str, t.Any] | None:
        """
        Prepare the headers for a request.

        Filters out MISSING and formats primitives.
        """
        if headers is None:
            return None
        return filter_missing(
            {k: self._format_primitive(v) for k, v in headers.items()}
        )

    def _prepare_data(self, data: t.Any) -> t.Any:
        """
        Prepare the data (body) for a request.

        MISSING values are filtered out of dicts, lists, and tuples.
        Scalar elements, like UUIDs and enums, and converted to strings.
        """

        if not isinstance(data, (dict, list, tuple)):
            return self._format_primitive(data)

        # Strategy: Rely on object mutability to iteratively prepare data
        # after it has already been appended to a list / assigned in a dict.
        data = self._create_mutable_copy(data)
        unprocessed_data: deque[dict[str, t.Any] | list[t.Any]] = deque((data,))

        while unprocessed_data:
            current_data = unprocessed_data.popleft()

            if isinstance(current_data, dict):
                prepared_dict: dict[str, t.Any] = {
                    k: self._prepare_element(v, unprocessed_data)
                    for k, v in current_data.items()
                    if v is not MISSING
                }
                current_data.clear()
                current_data.update(prepared_dict)

            else:  # isinstance(current_data, list)
                prepared_list: list[t.Any] = [
                    self._prepare_element(v, unprocessed_data)
                    for v in current_data
                    if v is not MISSING
                ]
                current_data.clear()
                current_data.extend(prepared_list)

        return data

    def _prepare_element(
        self, element: t.Any, unprocessed_data: deque[dict[str, t.Any] | list[t.Any]]
    ) -> t.Any:
        if not isinstance(element, (dict, list, tuple)):
            return self._format_primitive(element)
        element = self._create_mutable_copy(element)
        unprocessed_data.append(element)
        return element

    @staticmethod
    def _create_mutable_copy(
        data: dict[str, t.Any] | list[t.Any] | tuple[t.Any, ...],
    ) -> dict[str, t.Any] | list[t.Any]:
        """
        Make a mutable copy of a non-scalar value.

        Tuples will be converted to lists.
        """

        if isinstance(data, tuple):
            return list(data)
        if isinstance(data, list):
            return data.copy()
        return data.copy()


class RequestsPlainTextProvider(RequestsRepresentationProvider):
    """The plain-text provider ensures that the body is text."""

    def encode(
        self,
        method: str,
        url: str,
        params: dict[str, t.Any] | None,
        data: t.Any,
        headers: dict[str, str],
    ) -> requests.Request:
        if not isinstance(data, (str, bytes)):
            raise TypeError(
                "Cannot encode non-text in a text request. "
                "Either manually encode the data or use `encoding=form|json` to "
                "correctly format this data."
            )
        return super().encode(
            method,
            url,
            data=self._prepare_data(data),
            params=self._prepare_params(params),
            headers=self._prepare_headers(headers),  # type: ignore[arg-type]
        )


class RequestsJsonProvider(RequestsRepresentationProvider):
    """
    This provider prepares request data as JSON. It also ensures that content-type is
    set, so that APIs requiring a content-type of "application/json" are able to read
    the data.

    When decoding response bodies, it decodes them as JSON content.
    """

    def encode(
        self,
        method: str,
        url: str,
        params: dict[str, t.Any] | None,
        data: t.Any,
        headers: dict[str, str],
    ) -> requests.Request:
        import requests

        if data is not None:
            headers = {"Content-Type": "application/json", **headers}

        return requests.Request(
            method,
            url,
            json=self._prepare_data(data),
            params=self._prepare_params(params),
            headers=self._prepare_headers(headers),
        )

    def decode_body(self, response: requests.Response) -> t.Any:
        return response.json()


class RequestsHttpFormProvider(RequestsRepresentationProvider):
    """
    This provider prepares request data as a form-encoded body.

    It requires that the input data is a dict -- any other datatype will result in
    errors.

    Decoding raises an error, as decoding with this format is not implemented.
    """

    def encode(
        self,
        method: str,
        url: str,
        params: dict[str, t.Any] | None,
        data: t.Any,
        headers: dict[str, str] | None,
    ) -> requests.Request:
        import requests

        if not isinstance(data, dict):
            raise TypeError("HttpFormProvider cannot encode non-dict data")
        return requests.Request(
            method,
            url,
            data=self._prepare_data(data),
            params=self._prepare_params(params),
            headers=self._prepare_headers(headers),
        )

    def decode_body(self, response: requests.Response) -> t.Any:
        raise NotImplementedError(
            "globus-sdk does not currently implement form body decoding."
        )
