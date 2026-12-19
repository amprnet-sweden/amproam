
import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "data" / "hardware.json"

NonNegativeNumber = Annotated[float, Field(ge=0)]
PositiveInteger = Annotated[int, Field(gt=0)]


class Hardware(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        allow_inf_nan=False,
    )

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    manufacturer: str = Field(min_length=1)
    model: str = Field(min_length=1)
    revision: str | None

    platform: Literal[
        "openwrt",
        "rutos",
        "routeros",
        "unifi",
        "Linux / hostapd",
    ]

    firmware: str | None
    firmware_source: HttpUrl | None
    cpu: str | None
    ram_mb_approx: PositiveInteger | None
    flash: str | None
    radios_and_ports: str | None

    multiple_ssids: str
    enterprise: str
    config: str
    vlan_isolation: str | None
    security_update_evidence: str | None

    power_input: str | None
    power_reference_w: NonNegativeNumber | None
    power_reference_type: str | None
    amproam_measured_w: NonNegativeNumber | None

    approx_price_sek: NonNegativeNumber | None
    price_source: HttpUrl | None
    price_note: str | None

    evidence_status: str | None
    amproam_profile_status: Literal[
        "reported-current-baseline",
        "pending-lab",
        "not-shortlisted",
    ]

    profile_evidence: str

    evaluation_role: str
    gate_status: str
    limitations: str | None

    sources: list[HttpUrl] = Field(min_length=1)


class EvaluationCriteria(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
    )

    required: list[str] = Field(min_length=1)
    optional: list[str]
    pending_team_decisions: list[str]


class HardwareDatabase(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
    )

    schema_version: Literal[3]
    study: Literal["AMPROAM"]
    as_of: str
    notes: str
    evaluation_criteria: EvaluationCriteria
    hardware: list[Hardware] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_unique_ids(self):
        ids = [device.id for device in self.hardware]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate hardware IDs")

        return self

    def get_device(self, device_id: str) -> Hardware:
        for device in self.hardware:
            if device.id == device_id:
                return device

        raise KeyError(f"Unknown hardware ID: {device_id}")

    def filter_platform(self, platform: str) -> list[Hardware]:
        return [
            device
            for device in self.hardware
            if device.platform == platform
        ]


def load_database(
    path: Path = DATABASE_PATH,
) -> HardwareDatabase:

    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    return HardwareDatabase.model_validate(data)


if __name__ == "__main__":
    database = load_database()

    print("AMPROAM Hardware Registry")
    print("-" * 60)
    print(f"Schema version: {database.schema_version}")
    print(f"Hardware entries: {len(database.hardware)}")
    print()

    for device in database.hardware:
        print(
            f"{device.id:<24} "
            f"{device.platform:<17} "
            f"{device.manufacturer}"
        )

    print()
    print("Database validation successful.")
