"""The MEO Fiber Gateway integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import FGWConfigEntry, FGWCoordinator

PLATFORMS = [Platform.DEVICE_TRACKER, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: FGWConfigEntry) -> bool:
    """Set up the router from a config entry."""
    coordinator = FGWCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    # One at a time, as the sensors are added to the devices of the trackers
    for platform in PLATFORMS:
        await hass.config_entries.async_forward_entry_setups(entry, [platform])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FGWConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
