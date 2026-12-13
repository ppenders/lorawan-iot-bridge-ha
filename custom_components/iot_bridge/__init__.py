import asyncio
import json
from datetime import datetime, timezone
import time
import logging
from datetime import timedelta
from homeassistant.components import mqtt
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from .protocol import decode, encode, encode_status, decode_diagnostics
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
        self.lock=asyncio.Lock()
        self.waiters={}
        self.tasks={}
        self.last_seen=None
        self.retries=0
        self.failed=0
        self.closed=False
        self.uptime=self.free_heap=self.min_heap=self.largest_heap=self.boot_count=self.reset_reason=self.watchdog=self.memory_latch=None
    @property
    def available(self):
        return bool(self.last and time.monotonic()-self.last<2700)
    async def receive(self,msg):
        try:
            d=json.loads(msg.payload)
            if d['deviceInfo']['devEui'].lower()!=self.eui or d['fPort']!=11: return
            if d.get('deduplicationId') and d['deduplicationId']==self.last_id: return
            known,online,on,tx,result=decode(d['data'])
            diag=decode_diagnostics(d['data'])
        except (ValueError,KeyError,TypeError):
            return
        if diag is not None:
            self.uptime,self.free_heap,self.min_heap,self.largest_heap,self.boot_count,reason,flags=diag
            self.reset_reason={0:"Unknown",1:"Power on",2:"External",3:"Software",4:"Panic",5:"Interrupt watchdog",6:"Task watchdog",7:"Watchdog",8:"Deep sleep",9:"Brownout",10:"SDIO"}.get(reason,str(reason))
            self.watchdog="Active" if flags&1 else "Inactive"
            self.memory_latch="Set" if flags&2 else "Clear"
        self.last_id=d.get('deduplicationId')
        self.known|=known
        self.online=online & known
        self.on=on & self.online
        self.last=time.monotonic()
        self.last_seen=datetime.now(timezone.utc)
        waiter=self.waiters.get(tx)
        if waiter and not waiter.done() and result:
            waiter.set_result((online,on,result))
        rx=d.get('rxInfo',[])
        if rx:
            best=max(rx,key=lambda r:r.get('rssi',-999))
            self.rssi=best.get('rssi'); self.snr=best.get('snr')
        async_dispatcher_send(self.hass,self.signal)
    async def exchange(self,slot=None,on=None):
        self.tx=(self.tx+1)%256
        tx=self.tx
        future=asyncio.get_running_loop().create_future()
        self.waiters[tx]=future
        try:
            data=encode_status(tx) if slot is None else encode(slot,on,tx)
            await mqtt.async_publish(self.hass,self.topic+'/command/down',json.dumps({'devEui':self.eui,'confirmed':False,'fPort':10,'data':data}),qos=0,retain=False)
            return await asyncio.wait_for(future,25)
        except asyncio.TimeoutError:
            return None
        finally:
            self.waiters.pop(tx,None)
    async def refresh_status(self):
        async with self.lock:
            if not self.closed:
                return await self.exchange()
    async def command(self,slot,on):
        old=self.tasks.get(slot)
        if old: old.cancel()
        task=self.hass.async_create_task(self.run_command(slot,on))
        self.tasks[slot]=task
        def cleanup(t):
            if self.tasks.get(slot) is t: self.tasks.pop(slot,None)
        task.add_done_callback(cleanup)
    async def run_command(self,slot,on):
        bit=1<<(slot-1)
        def matches(reply):
            return reply is not None and bool(reply[0]&bit) and bool(reply[1]&bit)==on
        try:
            async with self.lock:
                for attempt in range(3):
                    if self.closed: return
                    if attempt: self.retries+=1
                    reply=await self.exchange(slot,on)
                    if matches(reply) and reply[2]==1: return
                    status=await self.exchange()
                    if matches(status) and status[2]==3: return
                    if status is None: break
                self.failed+=1
                _LOGGER.warning('Command not confirmed for slot %s',slot)
        finally:
            async_dispatcher_send(self.hass,self.signal)
    def close(self):
        self.closed=True
        for task in list(self.tasks.values()): task.cancel()
    async def tick(self,now):
        async_dispatcher_send(self.hass,self.signal)

async def async_setup_entry(hass,entry):
    b=Bridge(hass,entry)
    hass.data.setdefault(DOMAIN,{})[entry.entry_id]=b
    await hass.config_entries.async_forward_entry_setups(entry,['switch','sensor','binary_sensor','button'])
    entry.async_on_unload(await mqtt.async_subscribe(hass,b.topic+'/event/up',b.receive,qos=0))
    entry.async_on_unload(async_track_time_interval(hass,b.tick,timedelta(seconds=30)))
    entry.async_on_unload(b.close)
    return True

async def async_unload_entry(hass,entry):
    ok=await hass.config_entries.async_unload_platforms(entry,['switch','sensor','binary_sensor','button'])
    if ok: hass.data[DOMAIN].pop(entry.entry_id)
    return ok
