### Livebox Monitor prplOS APIs base class ###
# Tools to query a TR-181 data model, common to all prplOS based devices

import re

from LiveboxMonitor.api.LmApi import LmApi, LmApiException


# ################################ prplOS APIs base class ################################
# Use it as first parent, followed by the API class to adapt:
#   class MyPrplStatsApi(PrplApi, StatsApi)
# Any method which is not overridden raises an exception, as sysbus calls are refused by LmPrplSession.
class PrplApi(LmApi):

    ### Check a reply, raise exception if error
    def check_reply(self, reply, err_str):
        if isinstance(reply, dict):
            e = self.get_errors(reply)
            if e:
                raise LmApiException(f"{err_str}: {e}")
        if not isinstance(reply, list):
            raise LmApiException(f"{err_str} service error")
        return reply


    ### Check session
    def check_session(self):
        if not self._session:
            raise LmApiException("No session")


    ### Get objects - return a {object path: parameters} dictionary, empty if resource doesn't exist
    def get_objects(self, path, timeout=10):
        self.check_session()
        return self.map_objects(self.check_reply(self._session.get(path, timeout=timeout), path))


    ### Get several resources at once - return a merged {object path: parameters} dictionary
    # Resources can use wildcards - e.g. "Device.WiFi.SSID.*.Alias". The missing ones are ignored.
    def get_batch(self, paths, timeout=10):
        self.check_session()
        objects = {}
        for r in self.check_reply(self._session.get_batch(paths, timeout=timeout), paths[0]):
            if r.get("status") == 200:
                for path, params in self.map_objects(r.get("response") or []).items():
                    objects.setdefault(path, {}).update(params)
        return objects


    ### Execute a command
    def command(self, name, args=None, timeout=10):
        self.check_session()
        return self.check_reply(self._session.command(name, args, timeout=timeout), name)


    ### Convert a list of objects into a {object path: parameters} dictionary
    @staticmethod
    def map_objects(objects):
        return {o["path"]: dict(o.get("parameters") or {}) for o in objects if o.get("path")}


    ### Get instances of a multi-instance object - e.g. "Device.WiFi.SSID." - as a {path: parameters} dictionary
    @staticmethod
    def get_instances(objects, base):
        r = re.compile(re.escape(base) + r"\d+\.$")
        return {p: o for p, o in objects.items() if r.match(p)}


    ### Find first instance having the given parameter value - return path & parameters, or None & empty dictionary
    @staticmethod
    def find_instance(objects, base, param, value):
        for p, o in PrplApi.get_instances(objects, base).items():
            if o.get(param) == value:
                return p, o
        return None, {}


    ### Normalize a reference to an object into its path - e.g. "WiFi.SSID.1" -> "Device.WiFi.SSID.1."
    @staticmethod
    def ref_path(ref):
        if not ref:
            return None
        ref = ref.split(",")[0].strip().rstrip(".") + "."
        return ref if ref.startswith("Device.") else "Device." + ref


    ### Normalize a boolean, can be returned as 0/1 or false/true - None if not available
    @staticmethod
    def to_bool(value):
        return None if value is None else bool(value)


    ### Normalize a timestamp - precision is nanosecond while Python supports only microsecond before 3.11
    @staticmethod
    def to_timestamp(value):
        if (not value) or value.startswith(("0001-", "9999-")):
            return None
        return re.sub(r"(\.\d{6})\d+", r"\1", value)
