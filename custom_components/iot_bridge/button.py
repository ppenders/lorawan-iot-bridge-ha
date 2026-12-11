from homeassistant.components.button import ButtonEntity
from .entity import BridgeEntity

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Refresh(hass.data['iot_bridge'][entry.entry_id],'refresh','Refresh device status')])

class Refresh(BridgeEntity,ButtonEntity):
    async def async_press(self):
        await self.b.refresh_status()
