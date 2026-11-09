"""Schémas internes pour le contrat RADIUS."""
from datetime import datetime
from ipaddress import IPv4Address, IPv6Address
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class RadiusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RadiusAuthenticateRequest(RadiusRequest):
    username: str = Field(min_length=1, max_length=80)
    password: SecretStr
    nas_identifier: str = Field(min_length=1, max_length=160)
    nas_ip_address: IPv4Address | IPv6Address | None = None
    acct_session_id: str = Field(min_length=1, max_length=160)
    calling_station_id: str = Field(min_length=12, max_length=17)
    called_station_id: str = Field(min_length=1, max_length=160)
    framed_ip_address: IPv4Address | IPv6Address | None = None
    auth_method: Literal["PAP"]

    @field_validator("calling_station_id")
    @classmethod
    def validate_mac(cls, value: str) -> str:
        normalized = value.upper().replace("-", ":")
        parts = normalized.split(":")
        if len(parts) != 6 or any(len(part) != 2 or any(ch not in "0123456789ABCDEF" for ch in part) for part in parts):
            raise ValueError("Calling-Station-Id must be a MAC address")
        return normalized


class RadiusAccountingRequest(RadiusRequest):
    username: str = Field(min_length=1, max_length=80)
    nas_identifier: str = Field(min_length=1, max_length=160)
    nas_ip_address: IPv4Address | IPv6Address | None = None
    acct_session_id: str = Field(min_length=1, max_length=160)
    acct_status_type: Literal["Start", "Interim-Update", "Stop"]
    event_timestamp: datetime
    acct_session_time: int | None = Field(default=None, ge=0, le=2147483647)
    framed_ip_address: IPv4Address | IPv6Address | None = None
    calling_station_id: str | None = Field(default=None, max_length=17)
    input_octets: int | None = Field(default=None, ge=0, le=9223372036854775807)
    output_octets: int | None = Field(default=None, ge=0, le=9223372036854775807)
    acct_terminate_cause: str | None = Field(default=None, max_length=80)

    @field_validator("calling_station_id")
    @classmethod
    def validate_optional_mac(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.upper().replace("-", ":")
        parts = normalized.split(":")
        if len(parts) != 6 or any(len(part) != 2 or any(ch not in "0123456789ABCDEF" for ch in part) for part in parts):
            raise ValueError("Calling-Station-Id must be a MAC address")
        return normalized


class RadiusSessionResponse(BaseModel):
    session_id: int
    username: str
    nas_identifier: str
    acct_session_id: str
    status: str
    started_at: datetime
    ended_at: datetime | None
    expires_at: datetime | None
    client_ip: str | None
    mac_address: str | None
    input_octets: int
    output_octets: int
    close_reason: str
