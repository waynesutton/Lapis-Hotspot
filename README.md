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

## Before you install

Pamir documents [Terminal and file uploads](https://docs.pamir.ai/terminal) and the [screen and input protocol](https://docs.pamir.ai/hardware/window-protocol) for Lapis OS v1.0.0. These setup steps are specific to Lapis Hotspot. Hardware verification is pending.

The watcher needs one Wi-Fi adapter managed by NetworkManager, a user systemd bus, a sans-serif font and a 400 × 240 Lapis window with Back, focused input and fingerprint navigation enabled. Your iPhone needs a carrier plan with Personal Hotspot and a WPA-PSK compatible hotspot. The script cannot turn on Personal Hotspot.

## Setup on Lapis

1. Wayne: Download the [source ZIP](https://github.com/waynesutton/Lapis-Hotspot/archive/refs/heads/main.zip). In the paired Lapis app, open **Terminal > +**. In the files panel, choose **File actions (+) > Upload file** and select the ZIP. Terminal inserts its path at the prompt. Clear that line before entering commands. SSH can stay off.
2. Agent: In the same folder, check the tools as the normal `lapis` user. Stop if any check fails. The installer, management script and service all use `/usr/bin/python3` directly.

   ```sh
   command -v nmcli && command -v busctl &&
     /usr/bin/python3 -c 'import ctypes, sys; assert sys.version_info >= (3, 11); ctypes.CDLL("libcairo.so.2")'
   ```

   Pamir uses Nix for extra software. A Nix shell can change what `python3` runs without changing the interpreter the service uses. [Pamir's Python example](https://docs.pamir.ai/hardware/app-window-manager) uses `dbus_fast`, which this repository already includes. No system pip install is needed.

3. Agent: Extract the archive into a new private folder. Use the actual uploaded filename if Terminal renamed it. Keep this folder for management and removal.

   ```sh
   umask 077
   mkdir lapis-hotspot-source &&
     /usr/bin/python3 -m zipfile -e Lapis-Hotspot-main.zip lapis-hotspot-source &&
     cd lapis-hotspot-source/Lapis-Hotspot-main
   ```

4. Agent: From the folder containing this README, inspect the files and check for another Wi-Fi watcher. Restore executable permissions and run the offline tests. Stop if a test fails or another watcher is active.

   ```sh
   chmod +x install.sh manage
   /usr/bin/python3 -B -m unittest discover -s tests -v
   ```

5. Agent: After approval, run `./install.sh` without sudo. It copies local files and a user service. It leaves Wi-Fi unchanged and the service stopped.
6. Wayne: Run `./manage setup` in a private interactive terminal. Enter the iPhone name from **Settings > General > About > Name**. For automatic return, enter the name of a trusted saved Wi-Fi network with auto-connect enabled, or press Enter to skip. For a new profile, enter the hotspot password twice at the hidden prompts. Keep it out of chat. Setup can reuse one matching manual, metered WPA-PSK profile without reading its password. It refuses duplicates.
7. Agent: Run `./manage status`, then `./manage practice`. Practice opens the menu for up to 60 seconds without accessing NetworkManager.
8. Wayne: Try the controls on Lapis. Check that you can select **Connect once** and cancel with Back. Before a live test, confirm you can restore Wi-Fi locally and approve any cellular charges.
9. Agent: After approval, run `./manage watch` for a foreground test. Stop it with Ctrl+C before running `./manage start` for persistent use. Closing the paired app leaves Terminal sessions running. Restarting Lapis ends them.

## Day-to-day use

On iPhone, enable **Settings > Personal Hotspot > Allow Others to Join** and keep that screen open while connecting. If necessary try Maximize Compatibility. The Lapis prompt is local, so the companion page need not be reachable. When enabled with `./manage start`, the watcher starts with the user service manager. If a startup warning or other system screen interrupts it, the watcher waits for a normal window and checks again while offline. It never dismisses system warnings. The watcher responds to disconnection, not slow internet, captive portals or a disabled radio. After dismissal, reconnect to regular Wi-Fi or restart the watcher to rearm it.

### Optional status page

Run `./manage panel` from the source folder in a separate Terminal session. In the paired app, open [Settings > Web apps](https://docs.pamir.ai/terminal) and look for **localhost:8764**. The watcher alone does not start the panel.

Lapis has no documented setting for renaming Web apps. The page title is **Lapis Hotspot**. The panel also tries to set its Linux process name to `lapis-hotspot`. The companion app may still show `python3`, so use the port to identify it.

The panel listens on `127.0.0.1` and only accepts `localhost:8764` or `127.0.0.1:8764` as the HTTP Host. Access through the paired app still needs device testing. The page shows connection status and cached availability without network names or passwords. Stopping access in Web apps leaves the server running. Press Ctrl+C in its Terminal session to stop it.

### Optional return to Wi-Fi

After the selected saved Wi-Fi profile appears in two scans about 45 seconds apart, the watcher attempts to return. This can interrupt the session. Leave the field blank to disable it. A metered flag is not a data cap.

## Recovery and removal

1. Agent: Stop foreground commands with Ctrl+C. Use `./manage stop` to stop and disable the user service. Restore ordinary Wi-Fi using the device's normal Wi-Fi controls. Do not depend on a remote shell during an outage.
2. Agent: To change settings, rerun setup while stopped. To remove installed code and the unit, run `./manage uninstall` from the original folder. Keep this folder until removal. The installer owns the directory ~/.local/share/lapis-hotspot-community; do not store other files there.
3. Agent: Leave saved networks intact unless explicitly asked to remove them. Local settings are in ~/.config/lapis-hotspot/settings.json. Forgetting a profile in the system Wi-Fi settings can affect other apps too.

## Development

`hotspot.py` owns decisions and NetworkManager calls; `prompt.py` draws the focused window; `configure.py` enrolls a profile over D-Bus; `panel.py` serves read-only status. See [contributing](CONTRIBUTING.md), [release notes](CHANGELOG.md) and [third-party notices](NOTICE.md). Not affiliated with Apple or Pamir.

---

Built by [waynesutton.ai](https://waynesutton.ai) · [MIT license](LICENSE)
