import threading
from datetime import timedelta
from unittest.mock import Mock

import pytest

from globus_sdk.login_flows import LocalServerLoginError
from globus_sdk.login_flows.local_server_login_flow_manager import local_server
from globus_sdk.login_flows.local_server_login_flow_manager.local_server import (  # noqa: E501
    DEFAULT_HTML_TEMPLATE,
    RedirectHandler,
    RedirectHTTPServer,
)


def test_default_html_template_contains_expected_text():
    # basic integrity test
    assert "<h1>Globus Login Result</h1>" in DEFAULT_HTML_TEMPLATE.substitute(
        post_login_message="", login_result="Login successful"
    )


@pytest.mark.parametrize(
    "url,expected_result",
    [
        (b"localhost?code=abc123", "abc123"),
        (b"localhost?error=bad_login", LocalServerLoginError("bad_login")),
        (b"localhost", LocalServerLoginError(None)),
    ],
)
def test_server(url, expected_result):
    """
    Setup a RedirectHTTPServer and pass it mocked HTTP GET requests to have
    its RedirectHandler handle
    """
    server = RedirectHTTPServer(
        server_address=("", 0),
        handler_class=RedirectHandler,
        html_template=DEFAULT_HTML_TEMPLATE,
    )

    # setup Mocks to look like a connection to a file for reading the HTTP data
    mock_file = Mock()
    mock_file.readline.side_effect = [
        b"GET " + url + b" HTTP/1.1",
        b"Host: localhost",
        b"",
    ]
    mock_conn = Mock()
    mock_conn.makefile.return_value = mock_file

    # handle the request, then cleanup
    server.finish_request(mock_conn, ("", 0))
    server.server_close()

    # confirm expected results
    result = server.wait_for_code()
    if isinstance(result, str):
        assert result == expected_result
    elif isinstance(result, LocalServerLoginError):
        assert result.args == expected_result.args
    else:
        raise AssertionError("unexpected result type")


@pytest.fixture(params=[True, False], ids=["polling", "no-polling"])
def polling(request, monkeypatch):
    """
    Run each test with and without polling, regardless of the platform.
    Polling is only enabled by default on Windows with CPython 3.13 and below.
    """
    monkeypatch.setattr(local_server, "_POLL_FOR_CTRL_C", request.param)


@pytest.fixture
def server(polling, monkeypatch):
    monkeypatch.setattr(RedirectHTTPServer, "WAIT_TIMEOUT", timedelta(seconds=0.2))
    monkeypatch.setattr(RedirectHTTPServer, "_POLL_INTERVAL", timedelta(seconds=0.05))
    server = RedirectHTTPServer(
        server_address=("", 0),
        handler_class=RedirectHandler,
        html_template=DEFAULT_HTML_TEMPLATE,
    )
    yield server
    server.server_close()


def _wait_for_code_in_thread(server, watchdog_seconds=5):
    """
    Run `wait_for_code()` in a thread so that a wait with no timeout fails the test
    after a few seconds, rather than hanging the test run.
    """
    outcome = []

    def target():
        try:
            outcome.append(server.wait_for_code())
        except Exception as e:
            outcome.append(e)

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(timeout=watchdog_seconds)
    assert not thread.is_alive(), "wait_for_code() did not honor WAIT_TIMEOUT"
    return outcome[0]


def test_wait_for_code_times_out_after_wait_timeout(server):
    result = _wait_for_code_in_thread(server)
    assert isinstance(result, LocalServerLoginError)
    assert "timed out" in str(result)


@pytest.mark.parametrize("polling", [True], indirect=True)
def test_wait_for_code_never_blocks_for_longer_than_poll_interval(server):
    # Ctrl-C cannot interrupt an unbounded `Queue.get()` on Windows
    # with CPython 3.13 and below, so every wait must be short.
    get = Mock(wraps=server._auth_code_queue.get)
    server._auth_code_queue.get = get

    _wait_for_code_in_thread(server)

    timeouts = [call.kwargs.get("timeout") for call in get.call_args_list]
    assert len(timeouts) > 1
    assert all(t is not None and t <= 0.05 for t in timeouts)


def test_wait_for_code_returns_code_that_arrives_after_several_polls(server):
    threading.Timer(0.1, server.return_code, args=("abc123",)).start()
    assert _wait_for_code_in_thread(server) == "abc123"
