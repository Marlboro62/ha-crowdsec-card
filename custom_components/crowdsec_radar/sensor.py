"""Capteurs."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

SENSORS = {
    "ips": ("IP suspectes", "mdi:radar", lambda d: d["total_ips"]),
    "alertes": ("Alertes", "mdi:shield-alert", lambda d: d["total_alertes"]),
    "bloquees": ("IP bannies", "mdi:shield-lock", lambda d: d["bloquees"]),
    "ia": ("Robots IA", "mdi:robot", lambda d: d["categories"]["ia"]),
    "bot": ("Bots", "mdi:spider-web", lambda d: d["categories"]["bot"]),
    "scanner": ("Scanners", "mdi:magnify-scan", lambda d: d["categories"]["scanner"]),
    "force_brute": ("Force brute", "mdi:key-alert", lambda d: d["categories"]["force_brute"]),
    "malveillant": ("Malveillants", "mdi:skull", lambda d: d["categories"]["malveillant"]),
}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities(RadarSensor(entry, key) for key in SENSORS)


class RadarSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "IP"
    _unrecorded_attributes = frozenset({"maj", "pays", "categories"})

    def __init__(self, entry, key) -> None:
        super().__init__(entry.runtime_data)
        self._key = key
        self._attr_name, self._attr_icon, self._value = SENSORS[key]
        if key == "alertes":
            self._attr_native_unit_of_measurement = "alertes"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="CrowdSec Radar",
            manufacturer="CrowdSec", entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self):
        return self._value(self.coordinator.data)

    @property
    def extra_state_attributes(self):
        if self._key != "ips":
            return None
        data = self.coordinator.data
        # Lisible par tous les comptes : des nombres seulement, jamais les adresses.
        # « maj » prévient la carte que la liste a changé (commande crowdsec_radar/ips).
        return {
            "heures": self.coordinator.hours, "alertes": data["total_alertes"],
            "bloquees": data["bloquees"], "categories": data["categories"],
            "pays": data["pays"], "maj": data["maj"],
        }
