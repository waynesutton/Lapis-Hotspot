# Security policy and preview review

**Release decision: needs verification.** This source preview is intended for review and offline testing. It is not a physically validated release. Do not deploy on an unattended device without checking recovery first.

## Scope and trust

The local Linux account, D-Bus services, NetworkManager and Lapis input router are trusted. Anyone holding the unlocked device can confirm. A pad click is not biometric authentication. Other programs and the OS can switch Wi-Fi independently; this app cannot enforce system-wide consent. Personal Hotspot consumes billable data.

| Surface | Boundary and evidence |
| --- | --- |
| Setup | Interactive terminal only. Hidden confirmation; no CLI password, environment key or browser form. NetworkManager stores the new user-restricted credential. Settings contain private identifiers, not a password. Use a private terminal without input capture. |
| Physical controls | Window token, presentation and visibility guard input. Movement is not approval. Matched press/release only. Default decline. Practice runs a UI-only process with no activation code. |
| Watcher | Advisory lock, snapshot recheck, exact profile and adapter, manual metered policy, bounded commands. No saved approval. A second auto-connect profile is outside the app's control; remove conflicts before enabling. |
| Return | Explicit opt-in during setup. One trusted saved profile by name and UUID; two observations. A matching name alone is not proof of identity. Choose a secured home network, not public Wi-Fi. |
| Panel | Optional loopback GET / with fixed status labels, allowed Host, no secrets, scripts, cookies, scans or write routes. No identity check; anyone with local access or a forwarded port may see connection status. Never expose externally. |
| Installation | Standard user only; no download hooks. Fixed paths, no arbitrary user command. Uninstall preserves settings and credentials. No update daemon. |

## Evidence and limits

The watcher distinguishes explicit dismissal from interruption. A lost window cannot authorize activation. Idle selections reset without disconnecting a network. Offline tests exercise menu state, practice isolation, rendering, duplicate refusal, consent and retry, revalidation, interface checks, setup policy and a synthetic HTTP server. The status server rejects unexpected hosts and has no POST handler. A temporary home install and repeat install refusal were checked. The web-framework ledger does not model Python or D-Bus; the table above is the manual action inventory. No repository history was supplied. A static scanner cannot certify the device or third-party code.

Live setup, phone association, service boot, reconnect timing, hardware clicks, loss of focus, forwarded browser behavior and removal from a real device still require [device verification](docs/verification.md). A network state change between the final check and NetworkManager activation remains possible. Do not treat the user account as a multi-tenant security boundary.

## Reporting

Report sensitive issues privately to the maintainer using private vulnerability reporting when available. Include a sanitized reproduction, expected behavior and affected version. Do not post real SSIDs, UUIDs, logs with personal information, passwords or screenshots of settings. Stop the watcher if approval is bypassed.
