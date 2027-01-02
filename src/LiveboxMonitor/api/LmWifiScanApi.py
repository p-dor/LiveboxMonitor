### Livebox Monitor Wifi Scan APIs ###

import time

from LiveboxMonitor.api.LmApi import LmApi, LmApiException
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################
SCAN_TIMEOUT = 25       # A scan takes 2 to 5 seconds per radio band
SCAN_TRIES = 4          # Only one scan can run at a time, the device also runs its own ones
SCAN_RETRY_DELAY = 3    # In seconds
NULL_BSSID = "00:00:00:00:00:00"


# ################################ Wifi Scan APIs ################################
class WifiScanApi(LmApi):
    def __init__(self, api_registry):
        super().__init__(api_registry)


    ### Convert a comma separated list of channels into integers, devices can leave a comma at the end
    @staticmethod
    def parse_channels(channels):
        return [int(c) for c in str(channels or "").split(",") if c.strip().isdigit()]


    ### Get radio bands - returns a list of radios ordered by band, and the list of own networks
    def get_radios(self):
        base, radio, vap = self._api._intf.get_wifi_mibs()

        radios = []
        for key, r in radio.items():
            band = str(r.get("OperatingFrequencyBand") or "")
            scores = (r.get("ChannelMgt") or {}).get("Band") or {}
            radios.append({
                "Key": key,
                "Band": LmTools.extract_int_from_string(band) or 0,     # 2, 5 or 6
                "Name": band or key,
                "Enable": r.get("RadioStatus", "Up") == "Up",
                "Channel": r.get("Channel") or 0,
                "Bandwidth": LmTools.extract_int_from_string(str(r.get("CurrentOperatingChannelBandwidth") or "")) or 20,
                "Channels": self.parse_channels(r.get("PossibleChannels")),
                "Auto": bool(r.get("AutoChannelEnable")),
                "Load": r.get("ChannelLoad"),
                "Interference": r.get("Interference"),
                "Noise": r.get("Noise"),
                "LastChange": self.get_last_change(r),
                "Scores": [{"Channel": s.get("Channel") or 0,
                            "Bandwidth": LmTools.extract_int_from_string(str(s.get("Bandwidth") or "")) or 20,
                            "Free": s.get("Availability"),
                            "State": s.get("State") or "OK",
                            "Score": s.get("Score") or 0} for s in scores.values()]})
        radios.sort(key=lambda r: r["Band"])

        return radios, self.get_networks(base, vap)


    ### Get last time the channel changed, as a Livebox timestamp - returns None if unknown
    @staticmethod
    def get_last_change(radio):
        timestamp = ((radio.get("ChannelMgt") or {}).get("Stats") or {}).get("LastChange")
        return None if (not timestamp) or timestamp.startswith("0001") else timestamp


    ### Get own guest networks
    def get_guest_networks(self):
        base, _, vap = self._api._intf.get_wifi_mibs(True)
        return self.get_networks(base, vap)


    ### Extract own networks from interfaces setup
    @staticmethod
    def get_networks(base, vap):
        networks = []
        for key, v in vap.items():
            bssid = str(v.get("BSSID") or NULL_BSSID).upper()
            if bssid != NULL_BSSID:
                networks.append({"BSSID": bssid,
                                 "SSID": v.get("SSID") or "",
                                 "Radio": next(iter((base.get(key) or {}).get("LLIntf") or {}), None)})
        return networks


    ### Scan all networks around on a radio band - takes several seconds
    ### Returns the list of networks, and an error if only the results of the last device's own scan are available
    def scan(self, radio):
        service = f"NeMo.Intf.{radio}"
        error = None
        networks = None
        for i in range(SCAN_TRIES):
            try:
                networks = self.call_no_check(service, "scan", timeout=SCAN_TIMEOUT)
                error = None if isinstance(networks, list) else self.err_str(service, "scan", "service failed")
                break
            except LmApiException as e:
                error = str(e)
                if ("already running" not in error) or (i == SCAN_TRIES - 1):
                    break
                time.sleep(SCAN_RETRY_DELAY)

        if error:
            LmTools.error(error)
            networks = self.call_no_check(service, "getScanResults", timeout=SCAN_TIMEOUT)
            if not isinstance(networks, list):
                raise LmApiException(error)

        return [self.get_network(n) for n in networks if n.get("BSSID") and n.get("Channel")], error


    ### Convert a network returned by a scan
    @staticmethod
    def get_network(network):
        return {"SSID": network.get("SSID") or "",
                "BSSID": network["BSSID"].upper(),
                "Channel": network["Channel"],
                "Centre": network.get("CentreChannel") or network["Channel"],
                "Bandwidth": network.get("Bandwidth") or 20,
                "RSSI": network.get("RSSI") or network.get("SignalStrength") or -100,
                "Security": network.get("SecurityModeEnabled") or ""}


    ### Get the measured occupation per 20MHz channel - returns free time in % per channel, without counting own usage
    def get_free_time(self, radio):
        spectrum = self.call(f"NeMo.Intf.{radio}", "getSpectrumInfo", {"update": False}, timeout=SCAN_TIMEOUT)
        return {s["channel"]: min(100, (s.get("availability") or 0) + (s.get("ourUsage") or 0))
                for s in spectrum
                if s.get("channel") and s.get("noiselevel") and not s.get("isBanned")}      # Not measured if no noise
