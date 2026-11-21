"""Minimal asynchronous client for the RouterOS API over verified TLS."""

from __future__ import annotations

import asyncio
import ssl
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator, Iterable


class RouterOSApiError(RuntimeError):
    """A RouterOS API operation failed; credentials and server text are not exposed."""


def encode_length(length: int) -> bytes:
    """Encode a RouterOS API word length without constructing a large payload."""
    if length < 0:
        raise ValueError("RouterOS API word length cannot be negative")
    if length < 0x80:
        return bytes((length,))
    elif length < 0x4000:
        return bytes(((length >> 8) | 0x80, length & 0xFF))
    elif length < 0x200000:
        return bytes(((length >> 16) | 0xC0, (length >> 8) & 0xFF, length & 0xFF))
    elif length < 0x10000000:
        return bytes(((length >> 24) | 0xE0, (length >> 16) & 0xFF, (length >> 8) & 0xFF, length & 0xFF))
    elif length <= 0xFFFFFFFF:
        return b"\xF0" + length.to_bytes(4, "big")
    else:
        raise ValueError("RouterOS API words cannot exceed 2^32-1 bytes")


def encode_word(word: str | bytes) -> bytes:
    """Encode one RouterOS API word using its variable length prefix."""
    data = word.encode("utf-8") if isinstance(word, str) else word
    return encode_length(len(data)) + data


async def read_word_length(reader) -> int:
    """Read and decode one RouterOS API word length."""
    first = (await reader.readexactly(1))[0]
    if first < 0x80:
        return first
    if first < 0xC0:
        return ((first & 0x3F) << 8) | (await reader.readexactly(1))[0]
    if first < 0xE0:
        tail = await reader.readexactly(2)
        return ((first & 0x1F) << 16) | int.from_bytes(tail, "big")
    if first < 0xF0:
        tail = await reader.readexactly(3)
        return ((first & 0x0F) << 24) | int.from_bytes(tail, "big")
    if first == 0xF0:
        return int.from_bytes(await reader.readexactly(4), "big")
    raise RouterOSApiError("Unsupported RouterOS API control byte")


async def read_sentence(reader) -> list[str]:
    """Read a sentence terminated by a zero-length word."""
    words: list[str] = []
    while True:
        length = await read_word_length(reader)
        if length == 0:
            return words
        words.append((await reader.readexactly(length)).decode("utf-8", errors="replace"))


def parse_reply(words: Iterable[str]) -> tuple[str | None, dict[str, str]]:
    """Split a reply sentence into its kind and RouterOS attributes."""
    words = list(words)
    kind = words[0] if words and words[0].startswith("!") else None
    attributes: dict[str, str] = {}
    for word in words[1:]:
        if word.startswith("=") and "=" in word[1:]:
            key, value = word[1:].split("=", 1)
            attributes[key] = value
    return kind, attributes


class RouterOSApiSslClient:
    """One verified TLS connection with one authenticated API session."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        *,
        ca_file: str = "",
        timeout: float = 3.0,
    ):
        if not host or "://" in host or "/" in host or "@" in host or any(ch.isspace() for ch in host):
            raise ValueError("ROUTER_HOST must be a hostname or IP without a URL scheme")
        if not 1 <= port <= 65535:
            raise ValueError("RouterOS API SSL port is outside the valid range")
        if not username or not password:
            raise ValueError("RouterOS API SSL requires a username and password")
        if timeout <= 0:
            raise ValueError("RouterOS API SSL timeout must be positive")
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.ca_file = ca_file or None
        self.timeout = timeout
        self.reader = None
        self.writer = None

    async def __aenter__(self) -> "RouterOSApiSslClient":
        context = ssl.create_default_context(cafile=self.ca_file)
        try:
            self.reader, self.writer = await asyncio.wait_for(
                asyncio.open_connection(
                    self.host,
                    self.port,
                    ssl=context,
                    server_hostname=self.host,
                ),
                timeout=self.timeout,
            )
            replies = await self._exchange(
                ("/login", f"=name={self.username}", f"=password={self.password}")
            )
            self._raise_on_api_error(replies)
        except BaseException:
            await self._close()
            raise
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self._close()

    async def _close(self) -> None:
        writer, self.writer = self.writer, None
        self.reader = None
        if writer is None:
            return
        writer.close()
        try:
            await asyncio.wait_for(writer.wait_closed(), timeout=self.timeout)
        except (asyncio.TimeoutError, OSError):
            pass

    async def _exchange(self, words: Iterable[str]) -> list[tuple[str | None, dict[str, str]]]:
        if self.reader is None or self.writer is None:
            raise RouterOSApiError("RouterOS API SSL session is not connected")
        self.writer.write(b"".join(encode_word(word) for word in words) + b"\x00")
        await asyncio.wait_for(self.writer.drain(), timeout=self.timeout)
        replies: list[tuple[str | None, dict[str, str]]] = []
        while True:
            sentence = await asyncio.wait_for(read_sentence(self.reader), timeout=self.timeout)
            kind, attributes = parse_reply(sentence)
            replies.append((kind, attributes))
            if kind in {"!done", "!fatal"}:
                return replies

    @staticmethod
    def _raise_on_api_error(replies: list[tuple[str | None, dict[str, str]]]) -> None:
        if any(kind in {"!trap", "!fatal"} for kind, _ in replies):
            raise RouterOSApiError("RouterOS API rejected the operation")
        if not replies or replies[-1][0] != "!done":
            raise RouterOSApiError("RouterOS API returned an incomplete response")

    async def command(self, command: str, attributes: Iterable[tuple[str, str]] = ()) -> list[dict[str, str]]:
        if not command.startswith("/"):
            raise ValueError("RouterOS API commands must start with '/'")
        words = [command, *(f"={key}={value}" for key, value in attributes)]
        replies = await self._exchange(words)
        self._raise_on_api_error(replies)
        return [data for kind, data in replies if kind == "!re"]


@asynccontextmanager
async def api_ssl_session(
    host: str,
    port: int,
    username: str,
    password: str,
    *,
    ca_file: str = "",
    timeout: float = 3.0,
) -> AsyncIterator[RouterOSApiSslClient]:
    client = RouterOSApiSslClient(
        host, port, username, password, ca_file=ca_file, timeout=timeout
    )
    async with client as connected:
        yield connected
