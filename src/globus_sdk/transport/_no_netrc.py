from __future__ import annotations

import requests

# NOTE: this module imports `requests` at import time, so it must only be imported
# lazily (e.g., when a `RequestsTransport` is constructed), in the same way that
# `requests` is.


class NoNetrcSession(requests.Session):
    """
    A ``requests.Session`` which does not apply ``~/.netrc`` credentials on redirects.

    The SDK sets ``Authorization`` headers (Bearer tokens or Basic credentials),
    so ``~/.netrc`` credentials must never replace them.

    Setting ``trust_env=False`` would prevent that,
    but it would also stop ``requests`` from using environment variables
    such as ``HTTPS_PROXY``.

    Thus, this class exists to skip the ``~/.netrc`` lookup on redirects
    without disabling proxy environment variables.

    Note that the SDK currently only calls ``Session.send()``,
    so ``Session.prepare_request()``, which also reads ``~/.netrc``, is not overridden.
    """

    def rebuild_auth(
        self, prepared_request: requests.PreparedRequest, response: requests.Response
    ) -> None:
        old = response.request.url
        new = prepared_request.url
        if (
            "Authorization" in prepared_request.headers
            and old is not None
            and new is not None
            # `types-requests` does not annotate `should_strip_auth`
            and self.should_strip_auth(old, new)  # type: ignore[no-untyped-call]
        ):
            del prepared_request.headers["Authorization"]
