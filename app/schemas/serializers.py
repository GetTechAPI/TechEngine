"""Builders that turn ORM models into response schemas (URLs, embeds, §7.4 refs)."""

from __future__ import annotations

from app.config import settings
from app.models.brand import Brand
from app.models.chipset import Chipset
from app.models.cpu import CPU
from app.models.device_catalog import DeviceCatalog
from app.models.gpu import DiscreteGPU
from app.models.laptop import Laptop
from app.models.mobile_device import MobileDeviceFields
from app.models.monitor import Monitor
from app.models.smartphone import Smartphone
from app.models.soc import SoC
from app.models.socket import Socket
from app.models.software import Software
from app.models.standard import Standard
from app.models.website import Website
from app.schemas.brand import BrandRead, BrandSummary
from app.schemas.chipset import ChipsetRead
from app.schemas.common import HybridRead, ManufacturerRef, ResourceRef
from app.schemas.cpu import CPURead, CPUScoreRead
from app.schemas.device_catalog import DeviceCatalogRead
from app.schemas.gpu import GPURead, GPUScoreRead
from app.schemas.laptop import LaptopRead
from app.schemas.mobile_device import MobileDeviceRead
from app.schemas.monitor import MonitorRead
from app.schemas.smartphone import ScoreRead, SmartphoneRead
from app.schemas.soc import SoCManufacturer, SoCRead, SoCScoreRead, SoCSummary
from app.schemas.socket import SocketRead
from app.schemas.software import SoftwareRead
from app.schemas.standard import StandardRead
from app.schemas.website import WebsiteRead
from app.services.scoring import CPUScore, GPUScore, Hybrid, PhoneScore, SoCScore

PREFIX = settings.api_version_prefix


def _whole_as_int(value: float | None) -> int | float | None:
    """8.0 → 8 so whole-GB phones keep their integer JSON; 0.125 stays a float."""
    if value is None:
        return None
    return int(value) if float(value).is_integer() else value


def url_for(resource: str, slug: str) -> str:
    """Build a versioned resource URL, e.g. ``/v1/smartphones/galaxy-s25``."""
    return f"{PREFIX}/{resource}/{slug}"


def _hybrid(hybrid: Hybrid) -> HybridRead:
    return HybridRead(
        index=hybrid.index,
        percentile=hybrid.percentile,
        tier=hybrid.tier,
        era=hybrid.era,
        source=hybrid.source,
    )


def cpu_score_read(score: CPUScore) -> CPUScoreRead:
    return CPUScoreRead(
        algorithm_version=score.algorithm_version,
        overall=score.overall,
        single=_hybrid(score.single),
        multi=_hybrid(score.multi),
    )


def gpu_score_read(score: GPUScore) -> GPUScoreRead:
    return GPUScoreRead(
        algorithm_version=score.algorithm_version,
        overall=score.overall,
        graphics=_hybrid(score.graphics),
    )


def soc_score_read(score: SoCScore) -> SoCScoreRead:
    return SoCScoreRead(
        algorithm_version=score.algorithm_version,
        overall=score.overall,
        cpu=_hybrid(score.cpu),
        system=_hybrid(score.system),
    )


def phone_score_read(score: PhoneScore) -> ScoreRead:
    return ScoreRead(
        algorithm_version=score.algorithm_version,
        overall=score.overall,
        performance=score.performance,
        camera=score.camera,
        battery=score.battery,
        display=score.display,
        value=score.value,
        perf=_hybrid(score.perf),
    )


def resource_ref(resource: str, slug: str, name: str) -> ResourceRef:
    return ResourceRef(slug=slug, name=name, url=url_for(resource, slug))


def brand_summary(brand: Brand) -> BrandSummary:
    assert brand.id is not None
    return BrandSummary(
        id=brand.id,
        slug=brand.slug,
        name=brand.name,
        country=brand.country,
        url=url_for("brands", brand.slug),
    )


def brand_read(brand: Brand) -> BrandRead:
    assert brand.id is not None
    return BrandRead(
        id=brand.id,
        slug=brand.slug,
        name=brand.name,
        country=brand.country,
        founded_year=brand.founded_year,
        logo_url=brand.logo_url,
        website=brand.website,
        source_urls=brand.source_urls,
        description_en=brand.description_en,
        description_ko=brand.description_ko,
        url=url_for("brands", brand.slug),
    )


def _manufacturer_ref(manufacturer: Brand) -> SoCManufacturer:
    return SoCManufacturer(
        slug=manufacturer.slug,
        name=manufacturer.name,
        url=url_for("brands", manufacturer.slug),
    )


def soc_summary(soc: SoC, manufacturer: Brand) -> SoCSummary:
    assert soc.id is not None
    return SoCSummary(
        id=soc.id,
        slug=soc.slug,
        name=soc.name,
        manufacturer=_manufacturer_ref(manufacturer),
        process_nm=soc.process_nm,
        gpu_name=soc.gpu_name,
        url=url_for("socs", soc.slug),
    )


def soc_read(soc: SoC, manufacturer: Brand, score: SoCScore) -> SoCRead:
    assert soc.id is not None
    return SoCRead(
        id=soc.id,
        slug=soc.slug,
        name=soc.name,
        manufacturer=_manufacturer_ref(manufacturer),
        release_date=soc.release_date,
        release_date_precision=soc.release_date_precision,
        process_nm=soc.process_nm,
        transistors_billion=soc.transistors_billion,
        cpu_config=soc.cpu_config,
        gpu_name=soc.gpu_name,
        gpu_cores=soc.gpu_cores,
        gpu_clock_mhz=soc.gpu_clock_mhz,
        npu_tops=soc.npu_tops,
        modem=soc.modem,
        score=soc_score_read(score),
        verified=soc.verified,
        source_urls=soc.source_urls,
        created_at=soc.created_at,
        updated_at=soc.updated_at,
        url=url_for("socs", soc.slug),
    )


def gpu_read(gpu: DiscreteGPU, manufacturer: Brand, score: GPUScore) -> GPURead:
    assert gpu.id is not None
    return GPURead(
        id=gpu.id,
        slug=gpu.slug,
        name=gpu.name,
        manufacturer=ManufacturerRef(
            slug=manufacturer.slug,
            name=manufacturer.name,
            url=url_for("brands", manufacturer.slug),
        ),
        architecture=gpu.architecture,
        segment=gpu.segment,
        release_date=gpu.release_date,
        release_date_precision=gpu.release_date_precision,
        msrp_usd=gpu.msrp_usd,
        cuda_cores=gpu.cuda_cores,
        stream_processors=gpu.stream_processors,
        rt_cores=gpu.rt_cores,
        tensor_cores=gpu.tensor_cores,
        memory_gb=gpu.memory_gb,
        memory_type=gpu.memory_type,
        memory_bus_bit=gpu.memory_bus_bit,
        memory_bandwidth_gbps=gpu.memory_bandwidth_gbps,
        base_clock_mhz=gpu.base_clock_mhz,
        boost_clock_mhz=gpu.boost_clock_mhz,
        tdp_w=_whole_as_int(gpu.tdp_w),
        pcie_version=gpu.pcie_version,
        fp32_tflops=gpu.fp32_tflops,
        blender_score=gpu.blender_score,
        score=gpu_score_read(score),
        verified=gpu.verified,
        source_urls=gpu.source_urls,
        url=url_for("gpus", gpu.slug),
    )


def cpu_read(cpu: CPU, manufacturer: Brand, score: CPUScore) -> CPURead:
    assert cpu.id is not None
    return CPURead(
        id=cpu.id,
        slug=cpu.slug,
        name=cpu.name,
        manufacturer=ManufacturerRef(
            slug=manufacturer.slug,
            name=manufacturer.name,
            url=url_for("brands", manufacturer.slug),
        ),
        release_date=cpu.release_date,
        release_date_precision=cpu.release_date_precision,
        segment=cpu.segment,
        architecture=cpu.architecture,
        socket=cpu.socket,
        socket_slug=cpu.socket_slug,
        process_node=cpu.process_node,
        cores=cpu.cores,
        threads=cpu.threads,
        p_cores=cpu.p_cores,
        e_cores=cpu.e_cores,
        base_clock_ghz=cpu.base_clock_ghz,
        boost_clock_ghz=cpu.boost_clock_ghz,
        l3_cache_mb=cpu.l3_cache_mb,
        tdp_w=_whole_as_int(cpu.tdp_w),
        max_tdp_w=cpu.max_tdp_w,
        integrated_graphics=cpu.integrated_graphics,
        memory_support=cpu.memory_support,
        msrp_usd=cpu.msrp_usd,
        score=cpu_score_read(score),
        verified=cpu.verified,
        source_urls=cpu.source_urls,
        created_at=cpu.created_at,
        updated_at=cpu.updated_at,
        url=url_for("cpus", cpu.slug),
    )


def smartphone_read(
    phone: Smartphone,
    brand: Brand,
    soc: SoC | None,
    soc_manufacturer: Brand | None,
    scores: PhoneScore,
) -> SmartphoneRead:
    assert phone.id is not None
    return SmartphoneRead(
        id=phone.id,
        slug=phone.slug,
        base_model_slug=phone.base_model_slug,
        name=phone.name,
        brand=brand_summary(brand),
        soc=soc_summary(soc, soc_manufacturer) if soc and soc_manufacturer else None,
        release_date=phone.release_date,
        release_date_precision=phone.release_date_precision,
        msrp_usd=phone.msrp_usd,
        model_numbers=phone.model_numbers,
        codenames=phone.codenames,
        ram_gb=_whole_as_int(phone.ram_gb),
        storage_options_gb=phone.storage_options_gb,
        variant=phone.variant,
        display=phone.display,
        cameras=phone.cameras,
        battery_mah=phone.battery_mah,
        charging_wired_w=phone.charging_wired_w,
        charging_wireless_w=phone.charging_wireless_w,
        weight_g=phone.weight_g,
        dimensions=phone.dimensions,
        ip_rating=phone.ip_rating,
        os=phone.os,
        os_version=phone.os_version,
        connectivity=phone.connectivity,
        image_url=phone.image_url,
        images=phone.images,
        image_license=phone.image_license,
        image_attribution=phone.image_attribution,
        model_3d=phone.model_3d,
        body=phone.body,
        score=phone_score_read(scores),
        verified=phone.verified,
        source_urls=phone.source_urls,
        created_at=phone.created_at,
        updated_at=phone.updated_at,
    )


def mobile_device_read(
    resource: str,
    device: MobileDeviceFields,
    brand: Brand,
    soc: SoC | None,
    soc_manufacturer: Brand | None,
) -> MobileDeviceRead:
    assert device.id is not None
    return MobileDeviceRead(
        id=device.id,
        slug=device.slug,
        base_model_slug=device.base_model_slug,
        name=device.name,
        brand=brand_summary(brand),
        soc=soc_summary(soc, soc_manufacturer) if soc and soc_manufacturer else None,
        release_date=device.release_date,
        release_date_precision=device.release_date_precision,
        msrp_usd=device.msrp_usd,
        model_numbers=device.model_numbers,
        codenames=device.codenames,
        ram_gb=device.ram_gb,
        storage_options_gb=device.storage_options_gb,
        variant=device.variant,
        display=device.display,
        cameras=device.cameras,
        battery_mah=device.battery_mah,
        charging_wired_w=device.charging_wired_w,
        charging_wireless_w=device.charging_wireless_w,
        weight_g=device.weight_g,
        dimensions=device.dimensions,
        ip_rating=device.ip_rating,
        os=device.os,
        os_version=device.os_version,
        connectivity=device.connectivity,
        image_url=device.image_url,
        images=device.images,
        image_license=device.image_license,
        image_attribution=device.image_attribution,
        verified=device.verified,
        source_urls=device.source_urls,
        created_at=device.created_at,
        updated_at=device.updated_at,
        url=url_for(resource, device.slug),
    )


def laptop_read(
    laptop: Laptop,
    brand: Brand,
    cpu: CPU | None,
    gpu: DiscreteGPU | None,
) -> LaptopRead:
    assert laptop.id is not None
    return LaptopRead(
        id=laptop.id,
        slug=laptop.slug,
        base_model_slug=laptop.base_model_slug,
        name=laptop.name,
        brand=brand_summary(brand),
        cpu=resource_ref("cpus", cpu.slug, cpu.name) if cpu else None,
        gpu=resource_ref("gpus", gpu.slug, gpu.name) if gpu else None,
        release_date=laptop.release_date,
        release_date_precision=laptop.release_date_precision,
        msrp_usd=laptop.msrp_usd,
        device_category=laptop.device_category,
        cpu_name=laptop.cpu_name,
        gpu_name=laptop.gpu_name,
        gpu_type=laptop.gpu_type,
        ram_gb=_whole_as_int(laptop.ram_gb),
        storage_gb=laptop.storage_gb,
        display=laptop.display,
        weight_g=laptop.weight_g,
        os=laptop.os,
        os_version=laptop.os_version,
        variant=laptop.variant,
        image_url=laptop.image_url,
        image_license=laptop.image_license,
        image_attribution=laptop.image_attribution,
        verified=laptop.verified,
        source_urls=laptop.source_urls,
        created_at=laptop.created_at,
        updated_at=laptop.updated_at,
        url=url_for("laptops", laptop.slug),
    )


def monitor_read(monitor: Monitor, brand: Brand) -> MonitorRead:
    assert monitor.id is not None
    return MonitorRead(
        id=monitor.id,
        slug=monitor.slug,
        base_model_slug=monitor.base_model_slug,
        name=monitor.name,
        brand=brand_summary(brand),
        release_date=monitor.release_date,
        release_date_precision=monitor.release_date_precision,
        msrp_usd=monitor.msrp_usd,
        size_inch=monitor.size_inch,
        resolution=monitor.resolution,
        aspect_ratio=monitor.aspect_ratio,
        refresh_hz=monitor.refresh_hz,
        panel_type=monitor.panel_type,
        curvature=monitor.curvature,
        hdr=monitor.hdr,
        ppi=monitor.ppi,
        features=monitor.features,
        rating=monitor.rating,
        variant=monitor.variant,
        image_url=monitor.image_url,
        image_license=monitor.image_license,
        image_attribution=monitor.image_attribution,
        verified=monitor.verified,
        source_urls=monitor.source_urls,
        created_at=monitor.created_at,
        updated_at=monitor.updated_at,
        url=url_for("monitors", monitor.slug),
    )


def software_read(software: Software) -> SoftwareRead:
    assert software.id is not None
    return SoftwareRead(
        id=software.id,
        slug=software.slug,
        name=software.name,
        release_date=software.release_date,
        developers=software.developers,
        publishers=software.publishers,
        operating_systems=software.operating_systems,
        programming_languages=software.programming_languages,
        licenses=software.licenses,
        genres=software.genres,
        verified=software.verified,
        source_urls=software.source_urls,
        created_at=software.created_at,
        updated_at=software.updated_at,
        url=url_for("software", software.slug),
    )


def website_read(website: Website) -> WebsiteRead:
    assert website.id is not None
    return WebsiteRead(
        id=website.id,
        slug=website.slug,
        name=website.name,
        homepage_url=website.homepage_url,
        launch_date=website.launch_date,
        owners=website.owners,
        languages=website.languages,
        verified=website.verified,
        source_urls=website.source_urls,
        created_at=website.created_at,
        updated_at=website.updated_at,
        url=url_for("websites", website.slug),
    )


def device_catalog_read(
    entry: DeviceCatalog,
    brand: Brand,
    soc: SoC | None,
    soc_manufacturer: Brand | None,
) -> DeviceCatalogRead:
    assert entry.id is not None
    return DeviceCatalogRead(
        id=entry.id,
        slug=entry.slug,
        base_model_slug=entry.base_model_slug,
        name=entry.name,
        brand=brand_summary(brand),
        soc=soc_summary(soc, soc_manufacturer) if soc and soc_manufacturer else None,
        model_numbers=entry.model_numbers,
        codenames=entry.codenames,
        marketing_names=entry.marketing_names,
        form_factor=entry.form_factor,
        device_type_guess=entry.device_type_guess,
        ram_gb=entry.ram_gb,
        soc_raw=entry.soc_raw,
        gpu_raw=entry.gpu_raw,
        screen_resolution=entry.screen_resolution,
        screen_density_dpi=entry.screen_density_dpi,
        android_sdk_min=entry.android_sdk_min,
        android_sdk_max=entry.android_sdk_max,
        release_year=entry.release_year,
        release_year_source=entry.release_year_source,
        promoted_to=entry.promoted_to,
        verified=entry.verified,
        source_urls=entry.source_urls,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
        url=url_for("device-catalog", entry.slug),
    )


def _maker_ref(manufacturer: Brand) -> ManufacturerRef:
    return ManufacturerRef(
        slug=manufacturer.slug,
        name=manufacturer.name,
        url=url_for("brands", manufacturer.slug),
    )


def socket_read(socket: Socket, manufacturer: Brand | None) -> SocketRead:
    assert socket.id is not None
    return SocketRead(
        id=socket.id,
        slug=socket.slug,
        name=socket.name,
        manufacturer=_maker_ref(manufacturer) if manufacturer else None,
        aliases=socket.aliases,
        release_date=socket.release_date,
        package_type=socket.package_type,
        pin_count=socket.pin_count,
        verified=socket.verified,
        source_urls=socket.source_urls,
        created_at=socket.created_at,
        updated_at=socket.updated_at,
        url=url_for("sockets", socket.slug),
    )


def chipset_read(chipset: Chipset, manufacturer: Brand, sockets: list[Socket]) -> ChipsetRead:
    assert chipset.id is not None
    return ChipsetRead(
        id=chipset.id,
        slug=chipset.slug,
        name=chipset.name,
        manufacturer=_maker_ref(manufacturer),
        aliases=chipset.aliases,
        series=chipset.series,
        release_date=chipset.release_date,
        sockets=[resource_ref("sockets", socket.slug, socket.name) for socket in sockets],
        segment=chipset.segment,
        cpu_overclocking=chipset.cpu_overclocking,
        memory_types=chipset.memory_types,
        max_memory_gb=chipset.max_memory_gb,
        pcie_version=chipset.pcie_version,
        usb_ports=chipset.usb_ports,
        sata_ports=chipset.sata_ports,
        tdp_w=chipset.tdp_w,
        process_nm=chipset.process_nm,
        verified=chipset.verified,
        source_urls=chipset.source_urls,
        created_at=chipset.created_at,
        updated_at=chipset.updated_at,
        url=url_for("chipsets", chipset.slug),
    )


def standard_read(standard: Standard) -> StandardRead:
    assert standard.id is not None
    return StandardRead(
        id=standard.id,
        slug=standard.slug,
        name=standard.name,
        kind=standard.kind,
        aliases=standard.aliases,
        specs=standard.specs,
        verified=standard.verified,
        source_urls=standard.source_urls,
        created_at=standard.created_at,
        updated_at=standard.updated_at,
        url=url_for("standards", standard.slug),
    )
