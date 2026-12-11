from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from .entity import BridgeEntity
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Online(hass.data['iot_bridge'][entry.entry_id],'online','Online')])
class Online(BridgeEntity,BinarySensorEntity):
    _attr_device_class=BinarySensorDeviceClass.CONNECTIVITY
    @property
    def is_on(self): return self.b.available
