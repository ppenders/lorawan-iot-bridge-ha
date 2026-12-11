import json
import time
import logging
from datetime import timedelta
from homeassistant.components import mqtt
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from .protocol import decode, encode
DOMAIN='iot_bridge'
_LOGGER=logging.getLogger(__name__)

class Bridge:
    def __init__(self,hass,entry):
        self.hass=hass
        self.entry=entry
        self.name=entry.data['name']
        self.eui=entry.data['dev_eui']
        self.topic=f"application/{entry.data['application_id']}/device/{self.eui}"
        self.signal=f'iot_bridge_{entry.entry_id}'
        self.known=self.online=self.on=0
        self.last=0
        self.rssi=self.snr=None
        self.last_id=None
        self.tx=0
    @property
    def available(self):
        return bool(self.last and time.monotonic()-self.last<2700)
    async def receive(self,msg):
        try:
            d=json.loads(msg.payload)
            if d['deviceInfo']['devEui'].lower()!=self.eui or d['fPort']!=11: return
            if d.get('deduplicationId') and d['deduplicationId']==self.last_id: return
            known,online,on,tx,result=decode(d['data'])
        except (ValueError,KeyError,TypeError):
            return
        self.last_id=d.get('deduplicationId')
        self.known|=known
        self.online=online & known
        self.on=on & self.online
        self.last=time.monotonic()
        rx=d.get('rxInfo',[])
        if rx:
            best=max(rx,key=lambda r:r.get('rssi',-999))
            self.rssi=best.get('rssi'); self.snr=best.get('snr')
        async_dispatcher_send(self.hass,self.signal)
    async def command(self,slot,on):
        self.tx=(self.tx+1)%256
        await mqtt.async_publish(self.hass,self.topic+'/command/down',json.dumps({'devEui':self.eui,'confirmed':False,'fPort':10,'data':encode(slot,on,self.tx)}),qos=0,retain=False)
    async def tick(self,now):
        async_dispatcher_send(self.hass,self.signal)

async def async_setup_entry(hass,entry):
    b=Bridge(hass,entry)
    hass.data.setdefault(DOMAIN,{})[entry.entry_id]=b
    await hass.config_entries.async_forward_entry_setups(entry,['switch','sensor','binary_sensor'])
    entry.async_on_unload(await mqtt.async_subscribe(hass,b.topic+'/event/up',b.receive,qos=0))
    entry.async_on_unload(async_track_time_interval(hass,b.tick,timedelta(seconds=30)))
    return True

async def async_unload_entry(hass,entry):
    ok=await hass.config_entries.async_unload_platforms(entry,['switch','sensor','binary_sensor'])
    if ok: hass.data[DOMAIN].pop(entry.entry_id)
    return ok
