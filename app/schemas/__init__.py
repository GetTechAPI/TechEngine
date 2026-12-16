"""Pydantic response schemas (§7.4 list, appendix C detail, §7.5 error)."""

from pydantic import BaseModel

from app.schemas import (
    brand,
    chipset,
    common,
    cpu,
    device_catalog,
    field_docs,
    gpu,
    laptop,
    mobile_device,
    monitor,
    smartphone,
    soc,
    socket,
    software,
    standard,
    website,
)
from app.schemas.brand import BrandRead, BrandSummary
from app.schemas.chipset import ChipsetRead
from app.schemas.common import ErrorBody, ErrorResponse, Page, ResourceRef
from app.schemas.device_catalog import DeviceCatalogRead
from app.schemas.laptop import LaptopRead
from app.schemas.monitor import MonitorRead
from app.schemas.smartphone import ScoreRead, SmartphoneRead
from app.schemas.soc import SoCManufacturer, SoCRead, SoCSummary
from app.schemas.socket import SocketRead
from app.schemas.software import SoftwareRead
from app.schemas.standard import StandardRead

# Every response field gets its description from one glossary (docs/FIELDS.md).
RESPONSE_MODELS = [
    obj
    for module in (brand, chipset, common, cpu, device_catalog, gpu, laptop, mobile_device,
                   monitor, smartphone, soc, socket, software, standard, website)
    for obj in vars(module).values()
    if isinstance(obj, type) and issubclass(obj, BaseModel) and obj.__module__ == module.__name__
]
field_docs.apply(RESPONSE_MODELS)

__all__ = [
    "Page",
    "ResourceRef",
    "ErrorBody",
    "ErrorResponse",
    "BrandRead",
    "BrandSummary",
    "SoCRead",
    "SoCSummary",
    "SoCManufacturer",
    "SmartphoneRead",
    "ScoreRead",
    "LaptopRead",
    "MonitorRead",
    "SoftwareRead",
    "DeviceCatalogRead",
    "SocketRead",
    "ChipsetRead",
    "StandardRead",
    "RESPONSE_MODELS",
]
