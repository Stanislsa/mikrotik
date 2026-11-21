import asyncio
from contextlib import asynccontextmanager

import pytest

from app.adapters import router_adapter as adapter_module
from app.adapters.router_adapter import RouterOSApiSslAdapter
from app.adapters.routeros_api_ssl import (
    RouterOSApiError,
    RouterOSApiSslClient,
    encode_length,
    encode_word,
    parse_reply,
    read_sentence,
    read_word_length,
)


@pytest.mark.parametrize(
    ("length", "prefix"),
    [
        (0, b"\x00"),
        (127, b"\x7f"),
        (128, b"\x80\x80"),
        (16383, b"\xbf\xff"),
        (16384, b"\xc0\x40\x00"),
        (2097151, b"\xdf\xff\xff"),
        (2097152, b"\xe0\x20\x00\x00"),
        (268435455, b"\xef\xff\xff\xff"),
        (268435456, b"\xf0\x10\x00\x00\x00"),
    ],
)
def test_routeros_api_word_length_encoding(length, prefix):
    assert encode_length(length) == prefix


@pytest.mark.parametrize(
    ("length", "prefix"),
    [
        (0, b"\x00"),
        (127, b"\x7f"),
        (128, b"\x80\x80"),
        (16383, b"\xbf\xff"),
        (16384, b"\xc0\x40\x00"),
        (2097151, b"\xdf\xff\xff"),
        (2097152, b"\xe0\x20\x00\x00"),
        (268435455, b"\xef\xff\xff\xff"),
        (268435456, b"\xf0\x10\x00\x00\x00"),
    ],
)
def test_routeros_api_word_length_decoding(length, prefix):
    async def test():
        reader = asyncio.StreamReader()
        reader.feed_data(prefix)
        reader.feed_eof()
        return await read_word_length(reader)
    assert asyncio.run(test()) == length


def test_parse_api_reply_attributes_with_equal_signs_in_values():
    assert parse_reply(("!re", "=.id=*1", "=comment=a=b")) == (
        "!re",
        {".id": "*1", "comment": "a=b"},
    )


def test_read_api_sentence_until_empty_word():
    async def test():
        reader = asyncio.StreamReader()
        reader.feed_data(wire_sentence("!re", "=.id=*1", "=user=student"))
        reader.feed_eof()
        return await read_sentence(reader)
    assert asyncio.run(test()) == ["!re", "=.id=*1", "=user=student"]


def wire_sentence(*words):
    return b"".join(encode_word(word) for word in words) + b"\x00"


class FakeWriter:
    def __init__(self):
        self.data = bytearray()
        self.closed = False

    def write(self, data):
        self.data.extend(data)

    async def drain(self):
        return None

    def close(self):
        self.closed = True

    async def wait_closed(self):
        return None


def test_api_ssl_client_logs_in_over_verified_tls_and_runs_a_read_command(monkeypatch):
    async def test():
        reader = asyncio.StreamReader()
        reader.feed_data(
            wire_sentence("!done")
            + wire_sentence("!re", "=version=6.49.19", "=board-name=RBD52G")
            + wire_sentence("!done")
        )
        reader.feed_eof()
        writer = FakeWriter()
        options = {}

        async def fake_open_connection(host, port, **kwargs):
            options.update(host=host, port=port, **kwargs)
            return reader, writer

        monkeypatch.setattr("app.adapters.routeros_api_ssl.asyncio.open_connection", fake_open_connection)
        client = RouterOSApiSslClient("router.example", 8729, "lab-user", "test-password")

        async with client as session:
            result = await session.command("/system/resource/print")

        assert result == [{"version": "6.49.19", "board-name": "RBD52G"}]
        assert options["host"] == "router.example"
        assert options["port"] == 8729
        assert options["server_hostname"] == "router.example"
        assert options["ssl"].check_hostname is True
        assert b"=name=lab-user" in writer.data
        assert b"=password=test-password" in writer.data
        assert writer.closed is True
    asyncio.run(test())


def test_api_ssl_client_rejects_router_traps_without_echoing_server_text(monkeypatch):
    async def test():
        reader = asyncio.StreamReader()
        reader.feed_data(wire_sentence("!trap", "=message=bad password") + wire_sentence("!done"))
        reader.feed_eof()
        writer = FakeWriter()

        async def fake_open_connection(*args, **kwargs):
            return reader, writer

        monkeypatch.setattr("app.adapters.routeros_api_ssl.asyncio.open_connection", fake_open_connection)
        client = RouterOSApiSslClient("router.example", 8729, "lab-user", "test-password")

        with pytest.raises(RouterOSApiError, match="rejected the operation") as error:
            async with client:
                pass

        assert "password" not in str(error.value)
        assert writer.closed is True
    asyncio.run(test())


def test_api_ssl_adapter_checks_session_removal_confirmation(monkeypatch):
    calls = []

    class FakeApi:
        async def command(self, command, attributes=()):
            calls.append((command, attributes))
            if command.endswith("/remove"):
                return []
            # First print returns the session to revoke, second print returns empty after removal
            if len(calls) == 1:  # First print
                return [{".id": "*1"}]
            return []  # Second print after remove

    @asynccontextmanager
    async def fake_session(*args, **kwargs):
        yield FakeApi()

    monkeypatch.setattr(adapter_module, "api_ssl_session", fake_session)
    adapter = RouterOSApiSslAdapter("router.example", 8729, "lab-user", "test-password")

    result = asyncio.run(adapter.revoke("*1"))

    assert result.confirmed is True
    assert result.detail == "router_revocation_confirmed"
    assert [call[0] for call in calls] == [
        "/ip/hotspot/active/print",
        "/ip/hotspot/active/remove",
        "/ip/hotspot/active/print",
    ]
    assert calls[1][1] == ((".id", "*1"),)


def test_api_ssl_adapter_confirms_already_absent_session(monkeypatch):
    class FakeApi:
        async def command(self, command, attributes=()):
            assert command == "/ip/hotspot/active/print"
            return []

    @asynccontextmanager
    async def fake_session(*args, **kwargs):
        yield FakeApi()

    monkeypatch.setattr(adapter_module, "api_ssl_session", fake_session)
    adapter = RouterOSApiSslAdapter("router.example", 8729, "lab-user", "test-password")

    result = asyncio.run(adapter.revoke("*1"))

    assert result.confirmed is True
    assert result.detail == "router_session_already_absent"


def test_api_ssl_adapter_rejects_invalid_references_without_network():
    adapter = RouterOSApiSslAdapter("router.example", 8729, "lab-user", "test-password")

    result = asyncio.run(adapter.revoke("../system/user"))

    assert result.attempted is False
    assert result.confirmed is False
    assert result.detail == "invalid_router_session_reference"


def test_api_ssl_adapter_rejects_disabled_tls_verification():
    with pytest.raises(ValueError, match="TLS verification"):
        RouterOSApiSslAdapter(
            "router.example", 8729, "lab-user", "test-password", verify_tls=False
        )
