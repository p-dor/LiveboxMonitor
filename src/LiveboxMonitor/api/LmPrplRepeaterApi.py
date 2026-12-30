### Livebox Monitor prplOS Wifi repeater APIs - Wifi Repeater 7 ###
# Those classes return the same structures as the sysbus ones, plus optional additional fields

from LiveboxMonitor.api.LmApi import LmApiException
from LiveboxMonitor.api.LmPrplApi import PrplApi
from LiveboxMonitor.api.LmLiveboxInfoApi import LiveboxInfoApi
from LiveboxMonitor.api.LmIntfApi import IntfApi
from LiveboxMonitor.api.LmWifiApi import WifiApi
from LiveboxMonitor.api.LmStatsApi import StatsApi
from LiveboxMonitor.api.LmRebootApi import RebootApi


# ################################ VARS & DEFS ################################
INFO = "Device.DeviceInfo."
BRIDGE = "Device.Bridging.Bridge."
ETHERNET = "Device.Ethernet.Interface."
IP = "Device.IP.Interface."
ROUTE = "Device.Routing.Router.1.IPv4Forwarding."
RADIO = "Device.WiFi.Radio."
SSID = "Device.WiFi.SSID."
ACCESS_POINT = "Device.WiFi.AccessPoint."
END_POINT = "Device.WiFi.EndPoint."

LAN_KEY = "bridge"              # Key of the interface representing the link with the Livebox
END_POINT_ALIAS = "ep"          # Prefix of the SSID aliases used to connect to the Livebox


# ################################ Info APIs ################################
class PrplRepeaterInfoApi(PrplApi, LiveboxInfoApi):

    ### Get repeater basic info
    # Do not get the full object as it includes the whole process list
    def get_device_info(self):
        params = ["Manufacturer", "ModelName", "SerialNumber", "HardwareVersion", "SoftwareVersion",
                  "AdditionalSoftwareVersion", "UpTime", "X_PRPL-COM_Country", "X_PRPL-COM_LastUpgradeDate",
                  "FirmwareImage.*.", "MemoryStatus.Total", "MemoryStatus.Free", "ProcessStatus.CPUUsage",
                  "TemperatureStatus.TemperatureSensor.*.Status", "TemperatureStatus.TemperatureSensor.*.Value"]
        objects = self.get_batch([INFO + p for p in params])
        d = objects.get(INFO)
        if not d:
            raise LmApiException(f"{INFO} service failed")

        d["Country"] = d.get("X_PRPL-COM_Country")
        d["LastUpgradeDate"] = self.to_timestamp(d.get("X_PRPL-COM_LastUpgradeDate"))
        d["RescueVersion"] = self.find_instance(objects, INFO + "FirmwareImage.", "Alias", "inactive")[1].get("Version")
        memory = objects.get(INFO + "MemoryStatus.", {})
        d["MemoryTotal"] = memory.get("Total")
        d["MemoryFree"] = memory.get("Free")
        d["CPUUsage"] = objects.get(INFO + "ProcessStatus.", {}).get("CPUUsage")
        sensors = self.get_instances(objects, INFO + "TemperatureStatus.TemperatureSensor.")
        d["Temperatures"] = [s["Value"] for _, s in sorted(sensors.items())
                             if (s.get("Status") == "Enabled") and (s.get("Value") is not None)]
        return d


    ### Get memory status
    def get_memory_status(self):
        d = self.get_objects(INFO + "MemoryStatus.").get(INFO + "MemoryStatus.")
        if not d:
            raise LmApiException(f"{INFO}MemoryStatus. service failed")
        return d


    ### Get time
    def get_time(self):
        t = self.get_objects("Device.Time.CurrentLocalTime").get("Device.Time.", {}).get("CurrentLocalTime")
        if not t:
            raise LmApiException("Device.Time. data error")
        return {"time": t[:19].replace("T", " ")}


    ### Get LAN IP interface - return its path and all IP objects
    def get_lan_interface(self):
        objects = self.get_objects("Device.IP.")
        path = self.find_instance(objects, IP, "Alias", "lan")[0]
        if not path:
            raise LmApiException("Device.IP. LAN interface not found")
        return path, objects


    ### Get default gateway IP address
    def get_gateway(self):
        for r in self.get_instances(self.get_objects("Device.Routing."), ROUTE).values():
            if (r.get("DestIPAddress") == "0.0.0.0") and (r.get("DestSubnetMask") == "0.0.0.0") and r.get("Enable"):
                return r.get("GatewayIPAddress")
        return None


    ### Get WAN status
    def get_wan_status(self):
        path, ip = self.get_lan_interface()
        ipv4 = next((a for a in self.get_instances(ip, path + "IPv4Address.").values()
                     if a.get("Enable") and a.get("IPAddress")), {})
        ipv6 = next((a for a in self.get_instances(ip, path + "IPv6Address.").values()
                     if a.get("Enable") and a.get("IPAddress")
                     and not a["IPAddress"].lower().startswith("fe80:")), {})
        link = self.get_objects("Device.Ethernet.Link.")
        link = link.get(self.ref_path(ip[path].get("LowerLayers")), {})

        return {"MACAddress": link.get("MACAddress"),
                "LinkState": link.get("Status"),
                "LinkType": self._api._intf.get_backhaul_type(),
                "Protocol": ipv4.get("AddressingType"),
                "ConnectionState": ip[path].get("Status"),
                "IPAddress": ipv4.get("IPAddress"),
                "SubnetMask": ipv4.get("SubnetMask"),
                "RemoteGateway": self.get_gateway(),
                "IPv6Address": ipv6.get("IPAddress"),
                "IPv6Prefix": ip.get(self.ref_path(ipv6.get("Prefix")), {}).get("Prefix")}


    ### Get MTU
    def get_mtu(self):
        path, ip = self.get_lan_interface()
        return ip[path].get("MaxMTUSize")


    ### Get uplink info
    def get_uplink_info(self):
        return {"IPv4Address": self.get_gateway(),
                "InterfaceName": self._api._intf.get_uplink_name()}


# ################################ Interface APIs ################################
# Interface keys are the aliases of the SSIDs and Ethernet interfaces, in lower case
class PrplRepeaterIntfApi(PrplApi, IntfApi):
    def __init__(self, api_registry):
        super().__init__(api_registry)
        self._layer_map = None


    ### Get the {object path: interface key} map
    def get_layer_map(self):
        if not self._layer_map:
            objects = self.get_batch([SSID + "*.Alias", ETHERNET + "*.Alias"])
            self._layer_map = {p: o["Alias"].lower() for p, o in objects.items() if o.get("Alias")}
        return self._layer_map


    ### Get bridge ports - return a {interface key: port parameters} dictionary, statistics being in "Stats"
    # Their counters are 64 bits, while the ones from SSIDs are recycling at 4Gb
    def get_ports(self):
        layer_map = self.get_layer_map()
        objects = self.get_objects("Device.Bridging.")
        ports = {}
        for bridge in self.get_instances(objects, BRIDGE):
            for path, port in self.get_instances(objects, bridge + "Port.").items():
                key = layer_map.get(self.ref_path(port.get("LowerLayers")))
                if key and not port.get("ManagementPort"):
                    port["Stats"] = objects.get(path + "Stats.", {})
                    ports[key] = port
        return ports


    ### Get the type of link with the Livebox - Wifi or Ethernet
    def get_backhaul_type(self):
        d = self.get_objects("WLanManager.Repeater.BackhaulType")
        return d.get("WLanManager.Repeater.", {}).get("BackhaulType")


    ### Get the key of the interface linked to the Livebox, None if unknown
    def get_uplink_key(self, ports):
        active = [k for k, p in ports.items() if p.get("Status") == "Up"]
        if self.get_backhaul_type() != "Ethernet":
            return next((k for k in active if k.startswith(END_POINT_ALIAS)), None)

        # No trace available with an Ethernet link, so the way to identify the port is an assumption:
        # if both ports are active then rely on the standard TR-181 flag, and give up if not set
        active = [k for k in active if k.startswith("eth")]
        if len(active) > 1:
            upstream = self.get_batch([ETHERNET + "*.Upstream"])
            layer_map = self.get_layer_map()
            flagged = [layer_map.get(p) for p, o in upstream.items() if o.get("Upstream")]
            active = [k for k in active if k in flagged]
        return active[0] if len(active) == 1 else None


    ### Get the friendly name of the interface linked to the Livebox
    def get_uplink_name(self):
        key = self.get_uplink_key(self.get_ports())
        if key and key.startswith(END_POINT_ALIAS):
            return (self.get_wifi_uplink() or {}).get("Name")
        return next((i["Name"] for i in self.get_list() if i["Key"] == key), self.get_backhaul_type())


    ### Get information about the Wifi link with the Livebox, None if there is no such link
    def get_wifi_uplink(self):
        objects = self.get_objects("Device.WiFi.", timeout=25)
        path, end_point = self.find_instance(objects, END_POINT, "Status", "Enabled")
        if not path:
            return None
        ssid = objects.get(self.ref_path(end_point.get("SSIDReference")), {})
        if ssid.get("Status") != "Up":
            return None
        radio = objects.get(self.ref_path(ssid.get("LowerLayers")), {})
        security = objects.get((self.ref_path(end_point.get("ProfileReference")) or "") + "Security.", {})
        stats = objects.get(path + "Stats.", {})
        band = radio.get("OperatingFrequencyBand")
        return {"Name": f"Wifi {band}" if band else "Wifi",
                "SSID": ssid.get("SSID"),
                "BSSID": ssid.get("BSSID"),
                "OperatingFrequencyBand": band,
                "Channel": radio.get("Channel"),
                "CurrentOperatingChannelBandwidth": radio.get("CurrentOperatingChannelBandwidth"),
                "ModeEnabled": security.get("ModeEnabled"),
                "SignalStrength": stats.get("SignalStrength"),
                "DownlinkRate": stats.get("LastDataDownlinkRate"),
                "UplinkRate": stats.get("LastDataUplinkRate")}


    ### Get Ethernet Interfaces setup - returns base, eth
    def get_eth_mibs(self):
        base = {}
        eth = {}
        for o in self.get_instances(self.get_objects(ETHERNET), ETHERNET).values():
            key = o.get("Alias", "").lower()
            max_rate = o.get("MaxBitRate")
            base[key] = {"Enable": self.to_bool(o.get("Enable")),
                         "Status": o.get("Status") == "Up",
                         "PowerSavingSupported": self.to_bool(o.get("EEECapability")),
                         "PowerSavingEnabled": self.to_bool(o.get("EEEEnable"))}
            eth[key] = {"CurrentBitRate": o.get("CurrentBitRate"),
                        "MaxBitRateSupported": max_rate if (max_rate or 0) > 0 else None,   # -1 means automatic
                        "CurrentDuplexMode": o.get("CurrentDuplexMode"),
                        "MACAddress": o.get("MACAddress")}
        if not base:
            raise LmApiException(f"{ETHERNET} service failed")
        return base, eth


    ### Get Wifi or Guest Interfaces setup - returns base, radio and vap
    def get_wifi_mibs(self, guest=False):
        objects = self.get_objects("Device.WiFi.", timeout=25)
        base = {}
        radio = {}
        vap = {}
        for path, ap in self.get_instances(objects, ACCESS_POINT).items():
            key = ap.get("Alias", "")
            if key.endswith("guest") != guest:
                continue
            ssid = objects.get(self.ref_path(ap.get("SSIDReference")), {})
            radio_path = self.ref_path(ssid.get("LowerLayers"))
            r = objects.get(radio_path, {})
            radio_key = r.get("Alias", radio_path)

            base[key] = {"Enable": self.to_bool(ap.get("Enable")),
                         "Status": ssid.get("Status") == "Up",
                         "LLIntf": {radio_key: {}}}

            radio[radio_key] = {**r,
                                "RadioStatus": r.get("Status"),
                                "MaxBitRate": r.get("MaxBitRate") or None,      # 0 means unknown
                                "AutoChannelSupported": self.to_bool(r.get("AutoChannelSupported")),
                                "AutoChannelEnable": self.to_bool(r.get("AutoChannelEnable")),
                                "MaxAssociatedDevices": ap.get("MaxAssociatedDevices"),
                                "ActiveAssociatedDevices": ap.get("AssociatedDeviceNumberOfEntries"),
                                "Noise": objects.get(f"{radio_path}Stats.", {}).get("Noise")}

            security = objects.get(path + "Security.", {})
            wps = objects.get(path + "WPS.", {})
            vap[key] = {"VAPStatus": ssid.get("Status"),
                        "MACAddress": ssid.get("MACAddress"),
                        "SSID": ssid.get("SSID"),
                        "SSIDAdvertisementEnabled": self.to_bool(ap.get("SSIDAdvertisementEnabled")),
                        "Security": {"ModeEnabled": security.get("ModeEnabled"),
                                     "WEPKey": security.get("WEPKey"),
                                     "PreSharedKey": security.get("PreSharedKey"),
                                     "KeyPassPhrase": security.get("KeyPassphrase")},
                        "WPS": {"Enable": self.to_bool(wps.get("Enable")),
                                "ConfigMethodsEnabled": wps.get("ConfigMethodsEnabled"),
                                "SelfPIN": wps.get("PIN")},
                        "MACFiltering": {"Mode": "On" if ap.get("MACAddressControlEnabled") else "Off"}}
        if not base:
            raise LmApiException("Device.WiFi. service failed")
        return base, radio, vap


# ################################ Wifi APIs ################################
class PrplRepeaterWifiApi(PrplApi, WifiApi):

    ### Get Wifi status
    def get_status(self):
        objects = self.get_batch([ACCESS_POINT + "*.Alias", ACCESS_POINT + "*.Enable", ACCESS_POINT + "*.Status",
                                  "WLanManager.Repeater.WPSPreference", "WLanManager.Repeater.BackhaulType",
                                  "WLanManager.Repeater.BackhaulManager.CurrentBackhaul", "SAHPairing.Status"])
        access_points = [a for a in self.get_instances(objects, ACCESS_POINT).values()
                         if not a.get("Alias", "").endswith("guest")]
        if not access_points:
            raise LmApiException(f"{ACCESS_POINT} service failed")
        manager = objects.get("WLanManager.Repeater.", {})
        backhaul = manager.get("BackhaulType")
        if backhaul == "Wifi":
            band = objects.get("WLanManager.Repeater.BackhaulManager.", {}).get("CurrentBackhaul")
            backhaul = f"Wifi {band}" if band else backhaul
        return {"Enable": any(a.get("Enable") for a in access_points),
                "Status": any(a.get("Status") == "Enabled" for a in access_points),
                "WPSMode": manager.get("WPSPreference"),
                "CurrentBackhaul": backhaul,
                "ReadOnlyStatus": True,         # Wifi is fully controlled by the Livebox
                "PairingStatus": objects.get("SAHPairing.", {}).get("Status")}


    ### Get enable status
    def get_enable(self):
        return self.get_status()["Enable"]


    ### Activate/Deactivate Wifi
    def set_enable(self, enable):
        raise LmApiException("Wifi of this repeater is controlled by the Livebox")


    ### Check if Wifi scheduler is present
    def has_scheduler(self):
        return False


    ### Check if guest Wifi status is available
    def has_guest(self):
        return True


# ################################ Statistics APIs ################################
class PrplRepeaterStatsApi(PrplApi, StatsApi):
    def __init__(self, api_registry):
        super().__init__(api_registry)
        self._ports = {}
        self._served = None


    ### Get interface statistics - return None if not available
    # All interfaces are returned at once by the device, so query it only when a same interface is asked again
    def get_intf(self, intf_key):
        if (self._served is None) or (intf_key in self._served):
            self._served = None
            ports = self._api._intf.get_ports()
            uplink = self._api._intf.get_uplink_key(ports)
            self._ports = {**ports, LAN_KEY: ports.get(uplink)}
            self._served = set()
        self._served.add(intf_key)

        port = self._ports.get(intf_key)
        if not port:
            return None
        s = port["Stats"]
        return {"RxBytes": s.get("BytesReceived", 0),
                "TxBytes": s.get("BytesSent", 0),
                "RxErrors": s.get("ErrorsReceived", 0),
                "TxErrors": s.get("ErrorsSent", 0)}


# ################################ Reboot APIs ################################
class PrplRepeaterRebootApi(PrplApi, RebootApi):

    ### Get device reboot info
    def get_info(self):
        d = self.get_objects(INFO + "Reboots.BootCount").get(INFO + "Reboots.")
        if not d:
            raise LmApiException(f"{INFO}Reboots. service failed")
        return {"BootCounter": d.get("BootCount")}


    ### Check if reboot history has shutdown information
    def has_shutdown_history(self):
        return False


    ### Get reboot history - most recent first
    def get_history(self):
        reboots = self.get_instances(self.get_objects(INFO + "Reboots."), INFO + "Reboots.Reboot.")
        reboots = sorted(reboots.items(), key=lambda r: r[1].get("TimeStamp", ""), reverse=True)
        return {p: {"BootDate": self.to_timestamp(r.get("TimeStamp")),
                    "BootCause": r.get("Cause"),
                    "BootReason": r.get("Reason"),
                    "FirmwareUpdated": self.to_bool(r.get("FirmwareUpdated"))} for p, r in reboots}


    ### Reboot the device
    def reboot_device(self, reason="GUI_Reboot"):
        self.command("Device.Reboot()", {"Cause": "LocalReboot", "Reason": reason})


    ### Factory reset
    def factory_reset(self, reason="GUI_Reset", timeout=120):
        self.command("Device.FactoryReset()", {"Cause": "LocalFactoryReset", "Reason": reason})
