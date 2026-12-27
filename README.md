# Lapis Hotspot

**Use an iPhone as a backup Wi-Fi connection for Lapis.** This community script waits for you to confirm each connection on the device. It uses Wi-Fi and requires no iPhone app, Bluetooth pairing or Apple Instant Hotspot.

## Screens

| Wi-Fi disconnected · default | Swipe left · ready to confirm |
| --- | --- |
| ![Not now selected](docs/default.png) | ![Connect once highlighted](docs/prompt.png) |
| **Connection requested** | **Retry requires a fresh click** |
| ![Trying the iPhone](docs/connecting.png) | ![Connection failed with Not now selected](docs/retry.png) |
| **Practice without switching** | **Practice result** |
| ![Practice prompt](docs/practice.png) | ![Practice complete](docs/complete.png) |

<details>
<summary>Mobile status page · read-only</summary>

<img src="docs/mobile.png" width="320" alt="Mobile page showing regular Wi-Fi and an iPhone in range">

</details>

The device images use the script's 400 × 240 renderer. The browser screenshot uses sample data, not a live connection.

The watcher waits for 15 seconds of disconnected Wi-Fi. On Lapis, **Not now** is selected initially. Swipe left or up to highlight **Connect once**, then physically click the pad or press Select. Right or down selects **Not now**. Back dismisses the prompt for this outage. After 25 seconds of inactivity, an unconfirmed selection resets to Not now. The live prompt no longer expires after two minutes. Losing focus clears pending input. A light tap does not authorize a connection. A failed attempt can show one fresh retry prompt. No background retry spends your approval twice.

**0.1.1 preview · Hardware verification pending.** This is a clean community edition, not an in-place upgrade for another watcher. Do not run two network managers or install over an existing prototype. See [security review](SECURITY.md) and the [device checklist](docs/verification.md).

## Requirements

Lapis with a 400×240 app window, focused input and fingerprint navigation enabled; one NetworkManager-managed Wi-Fi adapter; a user systemd bus; Python 3.11+ at /usr/bin/python3; nmcli, busctl, libcairo.so.2 and a sans-serif font. No root, package downloads or cloud account required. The iPhone needs a carrier plan with Personal Hotspot. WPA-PSK compatible hotspots only. Apple controls discoverability; the script cannot turn on the phone's hotspot.

## Setup on Lapis

1. Agent: Extract the ZIP into a private folder on Lapis. From the folder containing this README, inspect the files and run `python3 -B -m unittest discover -s tests -v`. If a ZIP client lost executable permissions, run `chmod +x install.sh manage`. Check for other Wi-Fi watchers first.
2. Agent: After installation approval, run `./install.sh` as the normal device user. This copies local files and a dormant user unit. It does not change Wi-Fi or start a service.
3. Agent: Start `./manage setup` in a private interactive terminal. The operator supplies the exact hotspot name from Settings > General > About > Name, optionally chooses a trusted saved Wi-Fi network for automatic return, and enters the hotspot password twice at hidden prompts. Never paste a password into chat. An existing matching manual, metered WPA-PSK profile can be reused without reading its password. Duplicates are refused, never edited.
4. Agent: Run `./manage status` and `./manage practice`. The latter opens the physical menu for up to 60 seconds without accessing NetworkManager. Confirm movement, selection and cancellation on the device before a live test.
5. Agent: Use `./manage watch` for foreground operation (Ctrl+C stops it), **or** `./manage start` for a persistent user service. Do not start both. A live test requires the operator's permission, a backup way to restore Wi-Fi and approval for potential cellular charges.

## Day-to-day use

On iPhone, enable **Settings > Personal Hotspot > Allow Others to Join** and keep that screen open while connecting. If necessary try Maximize Compatibility. The Lapis prompt is local, so the companion page need not be reachable. When enabled with `./manage start`, the watcher starts with the user service manager. If a startup warning or other system screen interrupts it, the watcher waits for a normal window and checks again while offline. It never dismisses system warnings. The watcher responds to disconnection, not slow internet, captive portals or a disabled radio. After dismissal, reconnect to regular Wi-Fi or restart the watcher to rearm it.

Optional status view: run `./manage panel` separately, then open [localhost:8764](http://localhost:8764/) through a supported Lapis port forward. The page only shows coarse status and cached availability, not names or passwords. It cannot switch networks. Stop with Ctrl+C. A busy port usually means another panel is running.

Optional return: after the selected saved Wi-Fi profile appears in two scans about 45 seconds apart, the watcher attempts to return. This can interrupt the session. Leave the field blank to disable it. A metered flag is not a data cap.

## Recovery and removal

1. Agent: Stop foreground commands with Ctrl+C. Use `./manage stop` to stop and disable the user service. Restore ordinary Wi-Fi using the device's normal Wi-Fi controls. Do not depend on a remote shell during an outage.
2. Agent: To change settings, rerun setup while stopped. To remove installed code and the unit, run `./manage uninstall` from the original folder. Keep this folder until removal. The installer owns the directory ~/.local/share/lapis-hotspot-community; do not store other files there.
3. Agent: Leave saved networks intact unless explicitly asked to remove them. Local settings are in ~/.config/lapis-hotspot/settings.json. Forgetting a profile in the system Wi-Fi settings can affect other apps too.

## Development

`hotspot.py` owns decisions and NetworkManager calls; `prompt.py` draws the focused window; `configure.py` enrolls a profile over D-Bus; `panel.py` serves read-only status. See [contributing](CONTRIBUTING.md), [release notes](CHANGELOG.md) and [third-party notices](NOTICE.md). MIT license. Not affiliated with Apple or Pamir.
