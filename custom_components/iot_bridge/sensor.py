from homeassistant.components.sensor import SensorEntity
from .entity import BridgeEntity
async def async_setup_entry(hass,entry,async_add_entities):
    b=hass.data['iot_bridge'][entry.entry_id]
    async_add_entities([Diagnostic(b,'rssi','RSSI','dBm'),Diagnostic(b,'snr','SNR','dB'),Diagnostic(b,'count','Connected devices',None),Diagnostic(b,'last_seen','Last seen',None),Diagnostic(b,'retries','Command retries',None),Diagnostic(b,'failed','Failed commands',None),Diagnostic(b,'uptime','Bridge uptime','s'),Diagnostic(b,'free_heap','Free heap','B'),Diagnostic(b,'min_heap','Minimum free heap','B'),Diagnostic(b,'largest_heap','Largest free memory block','B'),Diagnostic(b,'boot_count','Boot count',None),Diagnostic(b,'reset_reason','Last reset reason',None),Diagnostic(b,'watchdog','Watchdog status',None),Diagnostic(b,'memory_latch','Memory restart latch',None)])
class Diagnostic(BridgeEntity,SensorEntity):
    def __init__(self,b,key,name,unit):
        super().__init__(b,key,name); self.key=key; self._attr_native_unit_of_measurement=unit
        if key=='last_seen': self._attr_device_class='timestamp'
    @property
    def available(self): return self.b.available
    @property
    def native_value(self): return self.b.online.bit_count() if self.key=='count' else getattr(self.b,self.key)
