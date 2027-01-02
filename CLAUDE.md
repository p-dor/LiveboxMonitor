# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

LiveboxMonitor is a PyQt6 desktop GUI (plus pyqtgraph for graphs) to monitor and administrate Orange Livebox routers (4, 5, 6, 7, W7, S — **not** Livebox Pro 4, and WR7/prplOS-based boxes are ignored). It talks to the Livebox's `sysbus` JSON API over HTTP (`<url>/ws`). Published on PyPI as `LiveboxMonitor`; standalone Windows/macOS builds are made with PyInstaller. User documentation (README.md) is in French; code, comments and native UI strings are in English.

## Commands

```
pip install -r requirements.txt                 # deps: PyQt6, requests, python-dateutil, cryptography, pyqtgraph, wakepy, xmltodict
python src/LiveboxMonitor/lbm.py                # run from source (lbm.py forces import of the local package, not the PyPI one)
python src/LiveboxMonitor/lbm.py --redir http://livebox/=http://myproxy:2080   # URL redirection option
pip install .                                   # install as package -> `LiveboxMonitor` entry point (LiveboxMonitor.__main__:main)
```

PyInstaller specs are in `src/LiveboxMonitor/build/` (`PyInstall_Win32.spec`, `*_Console.spec`, MacOS variants); they reference `..\__main__.py` and are run from that `build/` directory. They hardcode a Python 3.14 path for `certifi/cacert.pem`.

There is no automated test suite, linter or CI. Verifying behaviour requires a real Livebox (the app signs in at startup and the UI is only built after a successful sign-in).

### Mockup "test mode"
`src/LiveboxMonitor/test/<model>/` holds JSON replies keyed by call signature (`<Service_with_underscores>_<method>[_<argsig>].json`, args hashed if > 50 chars). Setting `TEST_MODE = "lb6"` (folder name) in `api/LmApi.py` makes `LmApi.call_raw()` return those files instead of calling the Livebox, falling back to real calls when no file matches. The path is relative to the CWD, so run from `src/LiveboxMonitor/`. Never commit `TEST_MODE` set.

Other dev switches: `NO_THREAD = True` in `__main__.py` disables all background loops; `LogLevel` (0-3) in `Config.txt` drives `LmTools.log_debug()` output to stderr.

## Architecture

Package root: `src/LiveboxMonitor/`. Version lives in `__init__.py` (`__version__`, `__build__`) and also in `pyproject.toml`.

**API layer (`api/`)**
- `LmSession` handles authentication (context ID/cookies, session persistence, URL redirections, timeouts) and raw `request(service, method, args)` / `event_request()`.
- `LmApi` is the base class: `call()` (raises if status falsy), `call_no_check()`, `call_raw()`; all errors surface as `LmApiException`.
- One subclass per domain (`LmWifiApi`, `LmDeviceApi`, `LmFirewallApi`, …), all instantiated in `ApiRegistry` and accessed from UI code as `self._api._wifi`, `self._api._info`, etc. `ApiRegistry` is also instantiated per Wifi repeater (`is_repeater=True`), so API code must work against repeaters too.
- To add a new API domain: create the class deriving from `LmApi`, register it in `LmApiRegistry.py`.
- Model-specific behaviour is branched on `self._api._info.get_model()` which returns a number (4, 5, 6, 7, 7.1 = W7, 7.2 = S). Firmware differences are common; guard new calls by model and handle missing keys defensively.
- `docs/API Documentation/` contains generated Livebox API docs (produced by `app/LmGenApiDocumentation.py`); `docs/APICodingGuide.md` explains using the API layer standalone.

**UI layer**
- `__main__.py` defines `LiveboxMonitorUI(QMainWindow, LmDeviceList, LmInfo, LmGraph, …)`: every tab in `tabs/` is a **mixin class** merged into the single main window, so all tabs share `self` (state, `self._api`, `self._task`, helper methods). Watch for attribute/method name collisions across tab modules.
- Each tab module exports `TAB_NAME` (Qt object name, also used for tab-order persistence and tooltips) and a `create_*_tab()` method. Adding a tab requires updating `TAB_ORDER`, `init_ui()` and `tab_changed_event()` in `__main__.py` (the latter suspends/resumes the background loops per tab). Repeater and TV decoder tabs are dynamic (one per device, identified by the tab's `Key` property = MAC address).
- Background polling uses `app/LmThread.LmThread` subclasses (QThread + QTimer) defined at the bottom of tab modules: `LiveboxEventThread` (Livebox event stream, `LmEventsTab`), `LiveboxStatsThread` (`LmInfoTab`), `LiveboxWifiStatsThread` (`LmDeviceListTab`), `RepeaterStatsThread`, `TvDecoderStatusThread`. They communicate with the UI via Qt signals; the app is "dynamic" because device list etc. react to Livebox events.
- `tabs/LmDashboardTab.py` (first tab) is fed by hooks called from the events, device list and info tabs (`dashboard_*_event()`), the device list table being its source for device states. `DashboardThread` works only on request (`request_dashboard_data()`): every minute if the tab is displayed for what has no event (WAN, Wifi, calls), or fully (devices & traffic history too) on refresh and after a sleep. Its events journal is merged, never cleared.
- `tabs/LmMapTab.py` (network map) builds its tree from the topology (interfaces & links), kept live by `map_device_event()`, and from the device list table for names, IPs & states. `MapThread` works only on request, each minute if the tab is displayed. Switches are not provided by the Livebox: they are deduced in `add_map_switch()`. Positions chosen by the user are stored relative to the parent node in `LmConf.NetworkMap`, per Livebox MAC address.
- The connected devices list of the repeater tabs has no API call: it is rebuilt from the device list table (`get_connected_devices()`), on its model change signals. Repeater interfaces come from `_interface_map`, built only by `load_device_list()`: devices behind a repeater added meanwhile have an unknown link until a refresh.
- `dlg/LmWifiAnalysis.py` (Wifi networks around & channel advice) scans in background through `api/LmWifiScanApi.py`; the advice is computed by `app/LmWifiAdvisor.py`, which has no UI nor API call. It relies on the scores of the device, which are all 0 for the 5GHz band of the Livebox 5: they are then estimated from `getSpectrumInfo` and the networks found. A scan misses networks received at the noise limit, and automatic channels can change within minutes: results are accumulated over the scans, and the setups of the own access points (identified by BSSID) are read after the scan, their real channel replacing the scanned one and those not found being listed as not received. It never changes a setting: it closes and the caller opens the Wifi configuration dialog with the channel preselected.
- `app/LmTheme.py` holds the interface styles (`Modern` by default, `Classic` = Fusion, `Native`) and the light/dark color schemes. Never hardcode a color: use `LmTheme.color(name)` / `text_style(name)`, and add new names to `CLASSIC_COLORS`, `LIGHT_COLORS` and `DARK_COLORS`. `LmTheme.Modern` tells if the modern style is active; any UI change must work with the three styles and both schemes. Fonts must not be set in the global style sheet (it overrides the widgets' ones).
- With the modern style, `app/LmSidebar.py` replaces the tabs row (a new tab needs a sidebar group and icon) and button icons are assigned by Qt object name in `LmTheme.BUTTON_ICONS` through `LmConfig.set_tooltips()`. SVG icons (Lucide, ISC license) are embedded in `app/LmSvgIcons.py`. `custom_icons` always win over the built-in device icons.
- `app/LmSwitch.py` is the ON/OFF switch (Actions & Repeater tabs): it must only display a state read from the device (`load_state()`), `?` if unreadable, never the requested one; no confirmation message on success, errors are displayed.
- `dlg/` contains the modal dialogs; `app/LmQtTools.py` and `app/LmTableWidget.py` are shared widget helpers; `app/LmTask.py` shows the busy/status indicator (`self._task.start(...)/end()`).
- `app/LmConfig.py`: `LmConf` static class holding all preferences, loaded/saved as JSON `Config.txt` (passwords encrypted with `Key.txt`), profiles, `DCFG_*` defaults, device type/icon tables, interface name maps per model (`set_livebox_model()`), Livebox icon cache dirs (`lbcache_<firmware>`), and `set_tooltips()`. Config dir = the `lbm.py` folder when run from source, OS standard dirs (e.g. `%APPDATA%\LiveboxMonitor`) for PyPI/PyInstaller.

**Localization (`lang/`)**
- Native strings are English and wrapped with aliased getters imported per module, e.g. `from LiveboxMonitor.lang.LmLanguages import get_actions_label as lx, get_actions_message as mx`. `lx("Text")` looks up `LABELS[<area>]["Text"]`; `mx("Text", "key")` looks up `MESSAGES[<area>]["key"]`; untranslated strings fall back to English.
- Any new or changed UI string must be added to `LmLanguage_FR.py` (LABELS/MESSAGES under the right area key). Tooltips are keyed by Qt object names and must be added in both `LmLanguage_EN.py` and `LmLanguage_FR.py` TOOLTIPS. `LmLanguage_XX.py` is the template for new languages and should get the new keys too. A new area needs a new getter in `LmLanguages.py`.

## Repo notes

- Local, git-ignored folders: `back/`, `pdocs/`, `experiments/`, `tools/`, `dist/`, `src/LiveboxMonitor/dist/`, `lbcache_*/`, `exports/`, `custom_icons/`, and user files `Config.txt`, `Key.txt`, `MacAddrTable.txt`, `SpamCalls.txt` (they contain credentials/personal data — don't read into commits).
- Release notes are kept in `docs/ReleaseHistory.md`; user-facing features are documented (in French) in `README.md`.
- Code style: comment headers like `### Do something` above methods, two blank lines between methods, snake_case methods, double-quoted strings.
