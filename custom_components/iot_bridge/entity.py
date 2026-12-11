from homeassistant.helpers.entity import Entity
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.core import callback

class BridgeEntity(Entity):
    _attr_should_poll=False
    _attr_has_entity_name=True
    def __init__(self,b,key,name,slot=None):
        self.b=b; self.slot=slot
        self._attr_unique_id=f'{b.eui}_{key}'
        self._attr_name=name
        self._attr_device_info={'identifiers':{('iot_bridge',b.eui)},'name':b.name+' Bridge','manufacturer':'IoT Bridge'} if slot is None else {'identifiers':{('iot_bridge',f'{b.eui}_{slot}')},'name':f'{b.name} Shelly {slot}','manufacturer':'Shelly','via_device':('iot_bridge',b.eui)}
    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass,self.b.signal,self.update_state))
    @callback
    def update_state(self):
        self.async_write_ha_state()
