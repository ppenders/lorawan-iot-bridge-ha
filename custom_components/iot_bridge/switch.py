from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from .entity import BridgeEntity

async def async_setup_entry(hass,entry,async_add_entities):
    b=hass.data['iot_bridge'][entry.entry_id]; added=set()
    @callback
    def discover():
        new=[i for i in range(1,9) if b.known & (1<<(i-1)) and i not in added]
        added.update(new)
        if new: async_add_entities([Plug(b,i) for i in new])
    entry.async_on_unload(async_dispatcher_connect(hass,b.signal,discover))
    discover()

class Plug(BridgeEntity,SwitchEntity):
    def __init__(self,b,slot): super().__init__(b,f'slot_{slot}','Relay',slot)
    @property
    def available(self): return self.b.available and bool(self.b.online & (1<<(self.slot-1)))
    @property
    def is_on(self): return bool(self.b.on & (1<<(self.slot-1)))
    async def async_turn_on(self,**kwargs):
        if not self.available: raise HomeAssistantError('Shelly unavailable')
        await self.b.command(self.slot,True)
    async def async_turn_off(self,**kwargs):
        if not self.available: raise HomeAssistantError('Shelly unavailable')
        await self.b.command(self.slot,False)
