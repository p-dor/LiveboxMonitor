### Livebox Monitor Wifi channel advisor module ###

# No user interface and no call to the devices here, only computing on data returned by WifiScanApi


# ################################ VARS & DEFS ################################
CHANNELS_2G = [1, 6, 11]                # The only channels not overlapping each other
DFS_CHANNELS = range(52, 145)           # 5GHz channels shared with radars
WEATHER_CHANNELS = range(120, 129)      # Shared with weather radars, requires 10 minutes of silence so devices avoid them
STRONG_SIGNAL = -70                     # In dBm
SIGNAL_PENALTIES = [(-60, 20), (-70, 12), (-80, 6), (-999, 2)]      # Estimated disturbance of a network by minimum signal
MAX_PENALTY = 60
SCORE_MIN_RATIO = 1.25                  # Minimum gains to advise a change, on device's scores then on estimated ones
SCORE_MIN_GAIN = 20
ESTIMATE_MIN_GAIN = 15
RADAR_PENALTY = 5                       # Prefer a channel not shared with radars if estimated scores are close

# Advices
class Advice:
    OFF = "off"                         # Band is disabled
    FOLLOW = "follow"                   # Repeater connected by Wifi, uses the channel of the Livebox
    UNKNOWN = "unknown"                 # Not enough information
    OK = "ok"                           # Nothing to change
    BETTER = "better"                   # Another channel is clearly better
    OVERLAP = "overlap"                 # 2.4GHz channel overlapping the standard ones


# ################################ Channel tools ################################

### Get all the 20MHz channels used by a channel with a given bandwidth
def get_block(band, channel, bandwidth):
    count = max(1, bandwidth // 20)
    if (band == 2) or (count == 1):
        return [channel]
    first = 1 if band == 6 else (36 if channel < 100 else 100)
    start = first + ((channel - first) // (4 * count)) * 4 * count
    return [start + (4 * i) for i in range(count)]


### Get the channel to select to use a block - the devices use the preferred scanning channels on 6GHz: 5, 21, 37...
def get_main_channel(band, block):
    return next((c for c in block if (band == 6) and (c % 16 == 5)), block[0])


### Get the range of a block or a network in channel numbers, a channel number is 5MHz
def get_range(centre, bandwidth):
    return centre - (bandwidth / 10), centre + (bandwidth / 10)


### Get the range used by a radio
def get_radio_range(radio):
    block = get_block(radio["Band"], radio["Channel"], radio["Bandwidth"])
    return get_range(sum(block) / len(block), 20 * len(block))


### Get networks disturbing a range of channels, only the strongest one per access point as they can have several networks
def get_disturbing_networks(networks, channel_range):
    strongest = {}
    for n in networks:
        start, end = get_range(n["Centre"], n["Bandwidth"])
        if (start < channel_range[1]) and (end > channel_range[0]):
            key = (n["BSSID"][3:14], n["Channel"])      # Only first & last bytes differ between networks of an access point
            if (key not in strongest) or (n["RSSI"] > strongest[key]["RSSI"]):
                strongest[key] = n
    return list(strongest.values())


# ################################ Analysis ################################

### List the channels which can be selected with the current bandwidth, with their quality
### linked is the names of own access points connected by Wifi, they always have the same channel on 5 & 6GHz
def get_candidates(radio, networks, free_time, linked):
    band = radio["Band"]
    bandwidth = 20 if band == 2 else radio["Bandwidth"]

    # Trust the list of channels evaluated by the device, otherwise build it
    evaluated = {s["Channel"]: s for s in radio["Scores"] if s["Bandwidth"] == bandwidth}
    if evaluated:
        channels = list(evaluated)
    elif band == 2:
        channels = [c for c in CHANNELS_2G if c in radio["Channels"]]
    else:
        channels = [c for c in radio["Channels"]
                    if (get_main_channel(band, get_block(band, c, bandwidth)) == c) and set(get_block(band, c, bandwidth)) <= set(radio["Channels"])]

    candidates = []
    for c in sorted(channels):
        block = get_block(band, c, bandwidth)
        disturbing = get_disturbing_networks(networks, get_range(sum(block) / len(block), 20 * len(block)))
        e = evaluated.get(c, {})
        score = e.get("Score", 0)

        # Free time: from the device's evaluation, otherwise from the worst measured channel
        free = e.get("Free") if score else None
        measured = [free_time[b] for b in block if b in free_time]
        if (free is None) and (len(measured) == len(block)):
            free = min(measured)

        penalty = sum(next(p for s, p in SIGNAL_PENALTIES if n["RSSI"] >= s) for n in disturbing
                      if (band == 2) or (n.get("Owner") not in linked))
        weather = (band == 5) and any(b in WEATHER_CHANNELS for b in block)
        state = e.get("State", "OK")
        candidates.append({
            "Channel": c,
            "Block": block,
            "Networks": len(disturbing),
            "Free": free,
            "Score": score,
            "Estimate": round((100 if free is None else free) - min(penalty, MAX_PENALTY)),
            "Current": radio["Channel"] in block,
            "Radar": (band == 5) and any(b in DFS_CHANNELS for b in block),
            "Weather": weather,
            "Usable": (state == "OK") and not (weather and not score)})

    # If some channels are measured the other ones are not available
    if any(c["Free"] is not None for c in candidates):
        for c in candidates:
            c["Usable"] = c["Usable"] and (c["Free"] is not None)
    return candidates


### Analyse a radio band
### networks must have an Owner if they come from an own access point
### Returns candidates, if scores are estimated, advice, best channel if the advice is to change, own access points in conflict
def analyse(radio, networks, free_time, linked=(), follow=False, scanned=True):
    band = radio["Band"]
    candidates = get_candidates(radio, networks, free_time, linked)

    # The device's scores count all networks, including own ones which will follow any change of channel
    followers = (band != 2) and any(n.get("Owner") in linked for n in networks)
    estimated = followers or not any(c["Score"] for c in candidates)
    for c in candidates:
        c["Value"] = c["Estimate"] if estimated else c["Score"]

    result = {"Candidates": candidates, "Estimated": estimated, "Advice": Advice.UNKNOWN, "Best": None, "Conflicts": []}
    if not radio["Enable"]:
        result["Advice"] = Advice.OFF
        return result
    if follow and (band != 2):
        result["Advice"] = Advice.FOLLOW
        return result

    result["Conflicts"] = sorted({n["Owner"] for n in get_disturbing_networks(networks, get_radio_range(radio))
                                  if n.get("Owner") and (n["RSSI"] >= STRONG_SIGNAL) and ((band == 2) or (n["Owner"] not in linked))})

    if estimated and not scanned:       # Nothing to rely on
        return result

    current = next((c for c in candidates if c["Current"]), None)
    best = max((c for c in candidates if c["Usable"]), default=None,
               key=lambda c: (c["Value"] - (RADAR_PENALTY if estimated and c["Radar"] else 0), c["Current"]))
    if best is None:
        return result
    if current is None:
        if (band == 2) and not radio["Auto"]:
            result["Advice"] = Advice.OVERLAP
            result["Best"] = best["Channel"]
        return result

    if estimated:
        better = best["Value"] - current["Value"] >= ESTIMATE_MIN_GAIN
    else:
        better = bool(current["Value"]) and (best["Value"] >= current["Value"] * SCORE_MIN_RATIO) and (best["Value"] - current["Value"] >= SCORE_MIN_GAIN)
    result["Advice"] = Advice.BETTER if better else Advice.OK
    if better:
        result["Best"] = best["Channel"]
    return result
