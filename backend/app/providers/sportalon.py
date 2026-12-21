"""Sportalon adapter stub.

Sportalon is not connected. Public documentation only lists three opportunity
feeds. This adapter must not invent endpoints or claim a live integration.
"""

from app.config import settings
from app.providers.base import OddsProvider, ProviderNotConfigured, ProviderSnapshot, utcnow


class SportalonProvider(OddsProvider):
    name = "sportalon"
    simulated = False

    def fetch(self) -> ProviderSnapshot:
        raise ProviderNotConfigured(
            "Sportalon is not connected. No trial key, sample payload, or confirmed "
            "raw-odds API exists in this repository. Public docs list only "
            "GET /surebets/api/, /valuebets/api/, and /middles/api/. Do not invent "
            "endpoints. Keep DATA_SOURCE=simulated until a paid subscription and "
            "written commercial rights are confirmed."
        )

    def health(self) -> dict:
        configured = bool(settings.sportalon_api_key and settings.sportalon_base_url)
        return {
            "provider": self.name,
            "simulated": False,
            "status": "not_configured",
            "api_key_present": bool(settings.sportalon_api_key),
            "base_url_set": bool(settings.sportalon_base_url),
            "commercially_verified": False,
            "message": (
                "Adapter is a stub. Key presence does not mean the integration works. "
                if configured
                else "No Sportalon credentials configured."
            ),
        }
