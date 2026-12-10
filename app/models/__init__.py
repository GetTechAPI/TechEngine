"""SQLModel table models (§6 data model).

Importing this package registers every table on ``SQLModel.metadata``.
"""

from app.models.brand import Brand
from app.models.chipset import Chipset
from app.models.cpu import CPU
from app.models.device_catalog import DeviceCatalog
from app.models.gpu import DiscreteGPU
from app.models.laptop import Laptop
from app.models.mobile_device import PDA, Tablet, Watch
from app.models.monitor import Monitor
from app.models.smartphone import Smartphone
from app.models.soc import SoC
from app.models.socket import Socket
from app.models.software import Software
from app.models.standard import Standard

__all__ = [
    "Brand",
    "SoC",
    "Smartphone",
    "Tablet",
    "Watch",
    "PDA",
    "DiscreteGPU",
    "CPU",
    "Laptop",
    "Monitor",
    "Software",
    "DeviceCatalog",
    "Socket",
    "Chipset",
    "Standard",
]
