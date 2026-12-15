# BLACKWALL product direction (15 Dec 2026)

BLACKWALL is a mostly standalone classic ESP32 wireless diagnostics and security-observation device for environments the operator is authorized to assess. It is firmware on Arduino/FreeRTOS, not an OS, inline firewall, spectrum analyzer, or general IDS.

## First complete experience

Configure one owned 2.4 GHz access point. SPECTRE records bounded observations (BSSID, broadcast SSID, channel, RSSI, advertised security and coverage). SENTINEL learns a normal baseline and explains a controlled channel/security change. CORE shows status on OLED and retains bounded events. NEXUS presents a local timeline and export. A change is a clue, not proof of compromise.

## Modules and priority

| Module | User-facing behavior | Order |
| --- | --- | --- |
| CORE | Mode control, responsive scheduling, validated NVS settings, bounded events, reset/heap health, headless operation | First |
| SPECTRE | Authorized 2.4 GHz AP metadata, channel counts and coarse coverage estimates | First |
| SENTINEL | Versioned baseline, evidence and coverage in every explained alert; rules before ML | First |
| NEXUS | Local read-only telemetry, timeline and redacted exports | First |
| PHANTOM | BLE advertisements, RSSI and configured own-device presence; randomized addresses limit identity | After MVP |
| TRACE | Rate-limited checks of explicitly configured gateway/service/DNS/TLS targets | After MVP |
| WATCHTOWER | Aggregate lab management-frame counts with channel/time coverage | After MVP |
| CHAOS | Synthetic playback or laptop-side fault injection against owned test services, with duration cap and rollback | Lab mode |
| GHOST | Harmless decoy endpoint on an isolated lab network, bounded metadata logs | Lab mode |
| AEGIS | Challenge-bound signed approvals enforced by a paired app; RFID UID is presence hint only | Later |

OLED and serial are functional surfaces; dashboard, radio functions and alerting are not yet implemented. SG90/buzzer remain optional until electrical checks. USB is the baseline power source; no battery hardware is confirmed.

## Boundaries

Classic ESP32 sees 2.4 GHz Wi-Fi and shares its radio with BLE. Schedule scan windows and record coverage; a missed device may reflect poor coverage. Avoid 5/6 GHz and uninterrupted simultaneous-monitoring claims. Keep lab modes explicit and separate. Do not include radio jamming, deauthentication, flooding, credential capture or uncontrolled network scanning. A personal SSID does not contain RF interference to its members. Use service fault simulation for resilience demonstrations.

## Definition of useful

The first release must show a real before/after event for the owner's AP with a reason, timestamp, observation coverage, OLED status and matching dashboard timeline. It must also show a stable no-change control, bounded memory/logs and clean recovery from a missing OLED. Optional modules follow this end-to-end result.
