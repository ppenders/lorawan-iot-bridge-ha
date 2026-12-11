# IoT Bridge 0.1.0 — test release
Copy custom_components/iot_bridge into Home Assistant /config/custom_components, restart HA, then Settings > Devices & services > Add integration > IoT Bridge. Enter location, application UUID and DevEUI. Requires configured MQTT. Wait for a status uplink (up to 15 minutes). Switches use actual reported state. No automatic retries. Availability expires after 45 minutes without status. Slots are stable only as long as firmware slot mapping remains intact. Supports v0.3.3 switch protocol only; do not use with cover firmware until type discovery is implemented. MQTT downlink and HA runtime not yet tested. No DPF subscriptions.

## 0.2.0
Requires bridge firmware 0.3.5 for active status requests. Serializes commands; checks actual state before retrying; stops if status request times out. Up to two retries. Diagnostic counters reset on HA restart.
