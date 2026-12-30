#!/usr/bin/env python3
### Orange Wifi Repeater 7 (prplOS) emulator ###
# Standalone HTTP server to test LiveboxMonitor without the real device - uses only the standard library.
#
# 1. Start it:                   python emulators/wr7/wr7_emulator.py
# 2. In tabs/LmRepeaterTab.py:   WR7_EMULATOR = "127.0.0.1:8087"
# 3. Start LiveboxMonitor, and use "emulator" as password of the repeater.
#
# Based on dumps and traces of firmware SR7R_fr-1.1.8.12, with anonymized data (wr7_data.json).
# NOT confirmed by any trace, so only assumptions:
# - Ethernet link with the Livebox: which parameters are changing.
# - Lock after wrong passwords: number of attempts and duration. HTTP 429 comes from the code of the web interface.
# - Content of the events data.

import argparse
import copy
import datetime
import json
import os
import queue
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote


# ################################ VARS & DEFS ################################
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wr7_data.json")

# Parameters readable without being signed
PUBLIC_PATH = "Device.DeviceInfo."
PUBLIC_PARAMS = ["ProductClass", "ModelName", "SoftwareVersion", "SerialNumber", "Manufacturer"]

# Simulated traffic of each interface, in bytes per second: (received, sent)
TRAFFIC = {
    "ETH0":        (250_000, 2_500_000),
    "ETH1":        (0, 0),
    "vap2g0priv":  (400_000, 60_000),
    "vap5g0priv":  (90_000, 900_000),
    "vap2g0guest": (5_000, 40_000),
    "vap5g0guest": (10_000, 120_000)
}
COUNTER_32BITS = 2 ** 32

RE_PATH = re.compile(r"^[A-Za-z][\w-]*(\.([\w-]+|\*|\[[^\]]*\]))*\.?$")


# ################################ Device data model ################################
class Device:
    def __init__(self, options):
        self._options = options
        self._lock = threading.RLock()
        with open(DATA_FILE, encoding="utf-8") as f:
            self._initial_data = json.load(f)
        self._data = copy.deepcopy(self._initial_data)
        self._sessions = {}         # token -> [creation time, last use time]
        self._attempts = 0
        self._locked_until = 0
        self._down_until = 0
        self._streams = {}          # stream ID -> {"queue", "subscriptions"}
        self.start()


    ### Setup data according to options
    def start(self):
        self._boot_time = time.monotonic()
        d = self._data
        guest = self._options.guest
        for alias in ("vap2g0guest", "vap5g0guest"):
            d[self.find("Device.WiFi.SSID.", alias)].update({"Enable": int(guest), "Status": "Up" if guest else "Down"})
            d[self.find("Device.WiFi.AccessPoint.", alias)].update({"Enable": int(guest), "Status": "Enabled" if guest else "Disabled"})

        # Link with the Livebox
        backhaul = self._options.backhaul
        wired = backhaul != "wifi"
        d["WLanManager.Repeater."]["BackhaulType"] = "Ethernet" if wired else "Wifi"
        d["SAHPairing."]["Uplink"] = "Ethernet" if wired else "Wifi"
        self._uplink = backhaul.upper() if wired else "ep5g0"
        if wired:
            d[self.find("Device.Ethernet.Interface.", self._uplink)].update(
                {"Status": "Up", "CurrentBitRate": 2500 if backhaul == "eth0" else 1000, "CurrentDuplexMode": "Full"})
            d[self.find("Device.WiFi.SSID.", "ep5g0")]["Status"] = "Down"
            d[self.find("Device.WiFi.EndPoint.", "ep5g0")].update({"Enable": 0, "Status": "Disabled"})

        # Bridge ports have the status of their interface
        self._ports = {}
        for path, port in d.items():
            if re.match(r"Device\.Bridging\.Bridge\.\d+\.Port\.\d+\.$", path) and not port["ManagementPort"]:
                interface = port["LowerLayers"] + "."
                port["Status"] = d[interface]["Status"]
                self._ports[d[interface]["Alias"]] = (path + "Stats.", interface + "Stats.")
        self._base_counters = {p: dict(o) for p, o in d.items() if p.endswith(".Stats.") and "BytesSent" in o}


    ### Find the path of an object from its alias
    def find(self, base, alias):
        return next(p for p, o in self._data.items()
                    if re.match(re.escape(base) + r"\d+\.$", p) and o.get("Alias") == alias)


    ### Update living values
    def refresh(self):
        elapsed = time.monotonic() - self._boot_time
        d = self._data
        d["Device.DeviceInfo."]["UpTime"] = int(elapsed) + self._options.uptime
        now = datetime.datetime.now().astimezone()
        d["Device.Time."]["CurrentLocalTime"] = now.strftime("%Y-%m-%dT%H:%M:%S.%f") + "000" + now.isoformat()[-6:]
        d["Device.DeviceInfo.MemoryStatus."]["Free"] = 51300 + int(elapsed) % 60 * 100
        d["Device.DeviceInfo.ProcessStatus."]["CPUUsage"] = 3 + int(elapsed) % 7

        # All what is received by an interface is sent by another one: the uplink gets the opposite of the others
        rates = dict(TRAFFIC)
        if not self._options.guest:
            rates["vap2g0guest"] = rates["vap5g0guest"] = (0, 0)
        rates.pop(self._uplink, None)
        rates[self._uplink] = (sum(r[1] for r in rates.values()), sum(r[0] for r in rates.values()))
        for alias, (received, sent) in rates.items():
            bridge_stats, interface_stats = self._ports[alias]
            for path in (bridge_stats, interface_stats):
                base = self._base_counters[path]
                rx = base["BytesReceived"] + int(received * elapsed)
                tx = base["BytesSent"] + int(sent * elapsed)
                # SSID counters are recycling at 4Gb on the real device, not the ones of the bridge
                if "WiFi.SSID" in path:
                    rx %= COUNTER_32BITS
                    tx %= COUNTER_32BITS
                d[path].update({"BytesReceived": rx, "BytesSent": tx})


    ### Get a resource - return a list of objects, None if the format is wrong
    def get(self, path, signed):
        if (not RE_PATH.match(path)) or ("." not in path):
            return None
        with self._lock:
            self.refresh()
            object_path, _, param = path.rpartition(".")
            object_path += "."
            if object_path == "Device." and not param:
                return []

            pattern = ""
            for item in re.findall(r"\[[^\]]*\]|[^.\[\]]+", object_path):
                pattern += (r"\d+" if item.startswith("[") or item == "*" else re.escape(item)) + r"\."
            regex = re.compile(pattern + ("$" if param else ""))
            conditions = re.findall(r"(\w+)=='([^']*)'", object_path)

            reply = []
            for p, o in self._data.items():
                m = regex.match(p)
                if not m:
                    continue
                if conditions and any(str(self._data.get(m.group(0), {}).get(k)) != v for k, v in conditions):
                    continue
                if param and param not in o:
                    continue
                params = {param: o[param]} if param else dict(o)
                if not signed:
                    params = {k: v for k, v in params.items() if p == PUBLIC_PATH and k in PUBLIC_PARAMS}
                    if not params:
                        continue
                reply.append({"parameters": params, "path": p})
            return reply


    ### Sign in - return HTTP status, reply and seconds before next attempt
    def signin(self, user, password):
        with self._lock:
            now = time.monotonic()
            if now < self._locked_until:
                return 429, None, int(self._locked_until - now) + 1
            if (user != "admin") or (password != self._options.password):
                self._attempts += 1
                if self._attempts >= self._options.lock_threshold:
                    self._attempts = 0
                    self._locked_until = now + self._options.lock_time
                return 400, None, 0
            self._attempts = 0
            token = secrets.token_urlsafe(48)
            self._sessions[token] = [now, now]
            return 200, {"absoluteTimeout": self._options.absolute_timeout, "loginAttempts": 0,
                         "idleTimeout": self._options.idle_timeout, "sessionID": token}, 0


    ### Check session validity
    def is_signed(self, token):
        with self._lock:
            session = self._sessions.get(token)
            if session is None:
                return False
            now = time.monotonic()
            if (now - session[0] > self._options.absolute_timeout) or (now - session[1] > self._options.idle_timeout):
                del self._sessions[token]
                return False
            session[1] = now
            return True


    ### Close session
    def signout(self, token):
        with self._lock:
            self._sessions.pop(token, None)


    ### Check if the device is restarting
    def is_down(self):
        return time.monotonic() < self._down_until


    ### Execute a command - return False if unknown
    def command(self, name, args):
        if name not in ("Device.Reboot()", "Device.FactoryReset()"):
            return False
        reset = name == "Device.FactoryReset()"
        with self._lock:
            if reset:
                self._data = copy.deepcopy(self._initial_data)
            base = "Device.DeviceInfo.Reboots."
            reboots = self._data[base]
            index = max(int(p.split(".")[4]) for p in self._data if p.startswith(base + "Reboot.")) + 1
            boot = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=self._options.reboot_time)
            self._data[f"{base}Reboot.{index}."] = {
                "FirmwareUpdated": 0,
                "Cause": args.get("Cause", "RemoteFactoryReset" if reset else "RemoteReboot"),
                "TimeStamp": boot.strftime("%Y-%m-%dT%H:%M:%S.%f") + "000Z",
                "Alias": f"cpe-Reboot-{index}",
                "Reason": args.get("Reason", "Unknown")}
            reboots["BootCount"] += 1
            reboots["RebootNumberOfEntries"] += 1
            self._options.uptime = 0
            self._sessions.clear()
            for stream in self._streams.values():
                stream["queue"].put(None)
            self._down_until = time.monotonic() + self._options.reboot_time
            self.start()
        return True


    ### Open an event stream
    def open_stream(self, stream_id):
        with self._lock:
            stream = {"queue": queue.Queue(), "subscriptions": {}}
            self._streams[stream_id] = stream
            return stream


    ### Close an event stream
    def close_stream(self, stream_id, stream):
        with self._lock:
            if self._streams.get(stream_id) is stream:
                del self._streams[stream_id]


    ### Simulate devices joining and leaving the 2.4GHz access point, and notify subscribers
    def simulate_events(self):
        path = "Device.WiFi.AccessPoint.1."
        param = "AssociatedDeviceNumberOfEntries"
        while True:
            time.sleep(self._options.event_period)
            with self._lock:
                old = self._data[path][param]
                new = old - 1 if old > 11 else old + 1
                self._data[path][param] = new
                for stream in self._streams.values():
                    for subs_id, subs_path in stream["subscriptions"].items():
                        if subs_path in (path, path + param):
                            stream["queue"].put((subs_id, {"path": path, "parameters": {param: {"from": old, "to": new}}}))


# ################################ HTTP server ################################
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "WR7Emulator"
    device = None

    ### Log only method, path and status - never headers or payloads, as they contain credentials
    def log_request(self, code="-", size="-"):
        print(f"{time.strftime('%H:%M:%S')} {self.command:6} {unquote(self.path)[:110]} -> {int(code) if code != '-' else code}", flush=True)


    ### Send a reply
    def reply(self, status, data=None, headers=None):
        body = b"" if data is None else json.dumps(data, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)


    ### Get session token
    def token(self):
        kind, _, token = self.headers.get("Authorization", "").partition(" ")
        return token if kind.lower() == "bearer" else ""


    ### Read payload - return None if not JSON
    def payload(self):
        try:
            return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except ValueError:
            return None


    def do_GET(self):
        path = unquote(self.path).split("?")[0]
        if self.device.is_down():
            return self.reply(503)
        signed = self.device.is_signed(self.token())
        if path.startswith("/serviceElements/"):
            objects = self.device.get(path.removeprefix("/serviceElements/"), signed)
            if objects is None:
                return self.reply(404)
            if (not objects) and (not signed):
                return self.reply(401)
            return self.reply(200, objects or None)
        if path.startswith("/events/"):
            return self.stream_events(path.removeprefix("/events/")) if signed else self.reply(401)
        return self.reply(404)


    def do_POST(self):
        data = self.payload()       # Always read it, for the connection to be reusable
        path = unquote(self.path)
        if self.device.is_down():
            return self.reply(503)

        if path == "/session":
            if not isinstance(data, dict):
                return self.reply(400)
            status, reply, wait = self.device.signin(data.get("username"), data.get("password"))
            return self.reply(status, reply, {"Retry-After": str(wait)} if wait else None)

        signed = self.device.is_signed(self.token())
        if path == "/seBatch":
            if not isinstance(data, list):
                return self.reply(400)
            return self.reply(200, [self.batch_item(i, signed) for i in data])
        if not signed:
            return self.reply(401)
        if not isinstance(data, dict):
            return self.reply(400)

        if path == "/commands":
            name = data.get("command", "")
            if not self.device.command(name, data.get("inputArgs") or {}):
                return self.reply(400)
            return self.reply(202, [{"outputArgs": {name.split(".")[-1][:-2]: ""}, "executed": name}])

        if path.startswith("/events/"):
            stream = self.device._streams.get(path.removeprefix("/events/"))
            if (stream is None) or not (data.get("subs-id") and data.get("path")):
                return self.reply(400)
            stream["subscriptions"][data["subs-id"]] = data["path"]
            return self.reply(200, {"notifications": ["dm:object-changed"], "subs-id": data["subs-id"], "path": data["path"]})
        return self.reply(404)


    ### Process one item of a batch
    def batch_item(self, item, signed):
        path = item.get("path", "")
        r = {"action": "Get", "requested_path": path}
        objects = self.device.get(path, signed)
        if objects:
            return {**r, "response": objects, "status": 200}
        return {**r, "status": 403 if signed else 401}


    def do_DELETE(self):
        path = unquote(self.path)
        if self.device.is_down():
            return self.reply(503)
        if not self.device.is_signed(self.token()):
            return self.reply(401)
        if path == "/session":
            self.device.signout(self.token())
            return self.reply(200)
        if path.startswith("/events/"):
            stream_id, _, subs_id = path.removeprefix("/events/").partition("/")
            stream = self.device._streams.get(stream_id)
            if stream and stream["subscriptions"].pop(subs_id, None):
                return self.reply(200)
            return self.reply(400)
        return self.reply(404)


    ### Send events until the client disconnects
    def stream_events(self, stream_id):
        stream = self.device.open_stream(stream_id)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        self.close_connection = True
        event = ("heart-beat", "")
        event_id = 0
        try:
            while event is not None:
                event_id += 1
                text = f"id: {event_id}\nevent: {event[0]}\ndata: {json.dumps(event[1]) if event[1] else ''}\n\n".encode("utf-8")
                self.wfile.write(b"%x\r\n%s\r\n" % (len(text), text))
                self.wfile.flush()
                try:
                    event = stream["queue"].get(timeout=self.device._options.heartbeat)
                except queue.Empty:
                    event = ("heart-beat", "")
        except OSError:
            pass
        finally:
            self.device.close_stream(stream_id, stream)


# ################################ Main ################################
def get_options(args=None):
    p = argparse.ArgumentParser(description="Orange Wifi Repeater 7 emulator")
    p.add_argument("--port", type=int, default=8087)
    p.add_argument("--password", default="emulator", help="password of the 'admin' user")
    p.add_argument("--backhaul", choices=["wifi", "eth0", "eth1"], default="wifi",
                   help="link with the Livebox: Wifi, 2.5 Gb port (eth0) or 1 Gb port (eth1)")
    p.add_argument("--guest", action="store_true", help="activate the guest Wifi")
    p.add_argument("--idle-timeout", type=float, default=600, help="session idle timeout in seconds")
    p.add_argument("--absolute-timeout", type=float, default=3600, help="session absolute timeout in seconds")
    p.add_argument("--lock-threshold", type=int, default=3, help="number of wrong passwords before lock")
    p.add_argument("--lock-time", type=float, default=60, help="lock duration in seconds")
    p.add_argument("--reboot-time", type=float, default=20, help="reboot duration in seconds")
    p.add_argument("--event-period", type=float, default=10, help="period in seconds of simulated events")
    p.add_argument("--heartbeat", type=float, default=30, help="period in seconds of event stream heart-beats")
    p.add_argument("--uptime", type=int, default=730838, help="initial uptime in seconds")
    return p.parse_args(args)


### Create the server, only accessible from the local machine
def create_server(options):
    device = Device(options)
    threading.Thread(target=device.simulate_events, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", options.port), type("DeviceHandler", (Handler,), {"device": device}))
    server.daemon_threads = True
    return server


if __name__ == "__main__":
    options = get_options()
    server = create_server(options)
    print(f"WR7 emulator listening on 127.0.0.1:{server.server_port} - link with the Livebox: {options.backhaul}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
