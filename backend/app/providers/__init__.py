from app.config import settings
from app.providers.base import OddsProvider, ProviderNotConfigured
from app.providers.simulated import SimulatedProvider
from app.providers.sportalon import SportalonProvider


def get_provider() -> OddsProvider:
    source = (settings.data_source or "simulated").strip().lower()
    if source == "sportalon":
        return SportalonProvider()
    return SimulatedProvider()


__all__ = ["OddsProvider", "ProviderNotConfigured", "get_provider"]
