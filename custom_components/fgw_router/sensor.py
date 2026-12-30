"""Sensors for the devices connected to the MEO Fiber Gateway."""

from homeassistant.components.device_tracker import DOMAIN as DEVICE_TRACKER_DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN, RestoreSensor
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify

from .const import CONF_DEVICE_NAMES, CONF_TRACKED_DEVICES, DOMAIN, INTERFACE_SUFFIX
from .coordinator import FGWConfigEntry, FGWCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FGWConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create an interface sensor per selected device."""
    names = entry.options.get(CONF_DEVICE_NAMES, {})
    async_add_entities(
        FGWInterface(
            entry.runtime_data,
            mac,
            names.get(mac) or mac.upper(),
            _tracker_device(hass, mac),
        )
        for mac in entry.options.get(CONF_TRACKED_DEVICES, [])
    )


@callback
def _tracker_device(hass: HomeAssistant, mac: str) -> dr.DeviceEntry | None:
    """Return the device of the tracker.

    Before Home Assistant 2026.12, trackers only have one if another integration
    knows the device too.
    """
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(DEVICE_TRACKER_DOMAIN, DOMAIN, mac)
    tracker = registry.async_get(entity_id) if entity_id else None
    if tracker is None or tracker.device_id is None:
        return None
    return dr.async_get(hass).async_get(tracker.device_id)


class FGWInterface(CoordinatorEntity[FGWCoordinator], RestoreSensor):
    """The router interface that a device is, or was last, connected to."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(
        self,
        coordinator: FGWCoordinator,
        mac: str,
        name: str,
        device: dr.DeviceEntry | None,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._mac = mac
        self._attr_unique_id = f"{mac}{INTERFACE_SUFFIX}"
        # Base the ID on the address, like the tracker
        self.entity_id = f"{SENSOR_DOMAIN}.{slugify(self._attr_unique_id)}"
        self.device_entry = device
        # Home Assistant adds the name of the device, if there is one
        self._attr_has_entity_name = device is not None
        self._attr_name = "Interface" if device else f"{name} Interface"

    async def async_added_to_hass(self) -> None:
        """Restore the last interface, in case the device isn't connected."""
        await super().async_added_to_hass()
        if data := await self.async_get_last_sensor_data():
            self._attr_native_value = data.native_value
        self._update_value()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle a new update from the router."""
        self._update_value()
        super()._handle_coordinator_update()

    @callback
    def _update_value(self) -> None:
        """Set the current interface, or keep the last one."""
        self._attr_native_value = self.coordinator.router_data.interfaces.get(
            self._mac, self._attr_native_value
        )
