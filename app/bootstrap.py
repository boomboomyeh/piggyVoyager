import asyncio
import logging
from typing import Any

from app.config import Settings
from app.infrastructure.cookie_auth import CookieAuth
from app.infrastructure.google_geocoder import GoogleGeocoder
from app.infrastructure.pillow_exif_extractor import PillowExifExtractor
from app.infrastructure.pillow_image_converter import PillowImageConverter
from app.infrastructure.r2_client import R2Client
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.album_service import AlbumService
from app.service.auth_service import AuthService
from app.service.conversion_service import ConversionService
from app.service.geo_service import GeoService
from app.service.login_rate_limiter import LoginRateLimiter
from app.service.photo_service import PhotoService

logger = logging.getLogger(__name__)


async def bootstrap(settings: Settings, app_state: Any) -> None:
    """Wire infrastructure, load the metadata index, and inject services onto app_state."""
    client = R2Client(settings)
    storage = R2PhotoStorage(client)
    repository = R2MetadataRepository(client, settings.metadata_index_key)
    auth = CookieAuth(
        settings.auth_password,
        settings.session_secret_key,
        settings.session_max_age_seconds,
    )
    converter = PillowImageConverter(settings)
    exif_extractor = PillowExifExtractor()
    geocoder = GoogleGeocoder(
        settings.google_geocoding_api_key,
        settings.google_geocoding_timeout_seconds,
    )

    album = await repository.load()
    logger.info(
        "Application config loaded: photos=%d maps_key=%s geocoding_key=%s "
        "geocoding_timeout_seconds=%s",
        len(album.all()),
        "configured" if settings.google_maps_api_key else "missing",
        "configured" if settings.google_geocoding_api_key else "missing",
        settings.google_geocoding_timeout_seconds,
    )
    lock = asyncio.Lock()
    conversion_service = ConversionService(
        album,
        storage,
        repository,
        lock,
        converter,
        exif_extractor,
        geocoder,
    )

    app_state.settings = settings
    app_state.photo_service = PhotoService(
        album,
        storage,
        repository,
        lock,
        settings,
        conversion_service.enqueue,
    )
    app_state.album_service = AlbumService(album)
    app_state.auth_service = AuthService(auth)
    app_state.geo_service = GeoService(geocoder)
    app_state.login_rate_limiter = LoginRateLimiter(
        settings.login_max_failed_attempts,
        settings.login_failure_window_seconds,
    )
    app_state.conversion_service = conversion_service
    conversion_service.recover_pending()
