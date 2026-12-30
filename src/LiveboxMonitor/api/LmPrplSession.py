### Livebox Monitor prplOS session module ###
# Session with prplOS based devices, exposing a TR-181 data model over HTTP

import json
import socket
import threading
import time
import uuid
import requests

from LiveboxMonitor.api.LmSession import LmSession, DEFAULT_TIMEOUT
from LiveboxMonitor.tools import LmTools


# ################################ VARS & DEFS ################################
CLOSE_TIMEOUT = 2           # Session release is optional, do not wait too long for it
SCAN_TIMEOUT = 0.6

# Request methods
METHOD_GET = "Get"
METHOD_COMMAND = "Command"

# Session renewal results
RENEW_OK = 1
RENEW_FAILED = 0


# ################################ LmPrplSession class ################################

class LmPrplSession:

    ### Constructor
    def __init__(self, url, session_name="LiveboxMonitor"):
        # URL normalization & redirection handling
        self._url = LmSession.resolve_url(url)
        if self._url != url.rstrip(" /") + "/":
            print(f"Redirecting '{url}' to '{self._url}'.")

        self._verify = self._url.startswith("http://")
        self._user = ""
        self._password = ""
        self._name = session_name
        self._session = None
        self._token = None
        self._closed = True         # No automatic session renewal when explicitly closed
        self._refused = False       # True if the device refused the credentials, to never retry them automatically
        self._lock_time = 0         # Seconds to wait before being allowed to sign in, if locked by the device
        self._lock = threading.RLock()

        # Events
        self._stream_id = None
        self._event_stream = None
        self._event_socket = None
        self._last_event_id = None


    ### Sign in - return -1 in case of connectivity issue, 0 if sign failed, 1 if sign successful
    # new_session is only there for compatibility with LmSession, sessions are never saved
    def signin(self, user, password, new_session=True):
        with self._lock:
            self.close()
            self._user = user
            self._password = password
            self._refused = False
            self._closed = False
            return self.authenticate()


    ### Authenticate with current credentials - same return as signin()
    # WARNING: the device locks authentication after several wrong attempts
    def authenticate(self):
        self._token = None
        self._lock_time = 0
        if self._session is None:
            self._session = requests.Session()

        LmTools.log_debug(1, f"prplOS authentication ({self._name})")
        try:
            r = self._session.post(f"{self._url}session",
                                   data=json.dumps({"username": self._user, "password": self._password}),
                                   headers={"Accept": "*/*", "Content-Type": "application/json"},
                                   timeout=DEFAULT_TIMEOUT + LmSession.TimeoutMargin,
                                   verify=self._verify)
        except Exception as e:
            LmTools.error(str(e))
            self._session = None
            return -1
        LmTools.log_debug(2, f"Auth return HTTP {r.status_code}")

        # Wrong credentials
        if r.status_code in (400, 401, 403):
            LmTools.error(f"Authentication refused - HTTP {r.status_code}.")
            self._refused = True
            self._session = None
            return 0

        # Too many wrong attempts
        if r.status_code == 429:
            try:
                self._lock_time = max(int(r.headers.get("Retry-After", 0)), 1)
            except ValueError:
                self._lock_time = 1
            LmTools.error(f"Authentication locked by the device for {self._lock_time}s.")
            self._refused = True
            self._session = None
            return -1

        try:
            self._token = r.json()["sessionID"] if r.ok else None
        except (ValueError, KeyError, TypeError):
            pass
        if not self._token:
            LmTools.error(f"Auth error - invalid reply, HTTP {r.status_code}.")
            self._session = None
            return -1
        return 1


    ### Get time in seconds before next possible sign in, 0 if not locked
    def get_lock_time(self):
        return self._lock_time


    ### Close session
    def close(self):
        with self._lock:
            self._closed = True
            self.close_event_stream()
            if (self._session is not None) and self._token:
                try:
                    self._session.delete(f"{self._url}session",
                                         headers=self.get_headers(),
                                         timeout=CLOSE_TIMEOUT,
                                         verify=self._verify)
                except Exception as e:
                    LmTools.log_debug(1, f"Session release failed: {e}")
            self._session = None
            self._token = None


    ### Get HTTP headers
    def get_headers(self, accept="*/*"):
        return {"Accept": accept,
                "Authorization": f"bearer {self._token}",
                "Content-Type": "application/json"}


    ### Renew the session if the token which failed is still the current one (idle & absolute timeouts)
    # Can be called from several threads, only the first one has to authenticate
    def renew(self, failed_token):
        with self._lock:
            if self._token and (self._token != failed_token):
                return RENEW_OK
            if self._closed or self._refused:
                return RENEW_FAILED
            LmTools.log_debug(1, f"Session expired, renewing ({self._name})")
            return RENEW_OK if self.authenticate() > 0 else RENEW_FAILED


    ### Send a HTTP request, renewing the session if expired - return HTTP response, or None if no session
    # Timeout can be a (connect, read) tuple
    def http_request(self, verb, path, data=None, timeout=DEFAULT_TIMEOUT, accept="*/*", stream=False):
        if not isinstance(timeout, tuple):
            timeout += LmSession.TimeoutMargin
        for attempt in range(2):
            session = self._session
            token = self._token
            if (session is None) or (not token):
                if self.renew(None) != RENEW_OK:
                    return None
                session = self._session
                token = self._token

            LmTools.log_debug(2, f"Request: {verb} {path}")
            start = time.monotonic()
            r = session.request(verb, self._url + path,
                                data=None if data is None else json.dumps(data),
                                headers=self.get_headers(accept),
                                timeout=timeout,
                                verify=self._verify,
                                stream=stream)
            LmTools.log_debug(2, f"HTTP {r.status_code}, duration: {time.monotonic() - start:.3f}s")

            if (r.status_code != 401) or attempt:
                return r
            r.close()
            if self.renew(token) != RENEW_OK:
                return None


    ### Send a HTTP request and decode JSON reply - return an error dictionary in case of failure
    def json_request(self, verb, path, data=None, silent=False, timeout=DEFAULT_TIMEOUT):
        try:
            r = self.http_request(verb, path, data, timeout)
        except requests.exceptions.Timeout as e:
            if not silent:
                LmTools.error(f"Request timeout error: {e}")
            return {"error": 2, "description": "Request timeout"}
        except Exception as e:
            if not silent:
                LmTools.error(f"Request error: {e}")
            return {"error": 3, "description": "Request exception", "info": str(e)}

        if r is None:
            return {"error": 1, "description": "No session"}
        if not r.ok:
            return {"error": r.status_code, "description": f"HTTP error {r.status_code}", "info": path}

        # An empty reply means that the resource does not exist
        t = r.content.decode("utf-8", errors="replace").strip()
        if not t:
            return []
        try:
            return json.loads(t)
        except ValueError:
            if not silent:
                LmTools.error("Bad json:", t)
            return {"error": 4, "description": "Bad JSON", "info": t}


    ### Get a resource - an object path must end with a dot, a parameter path must not
    # Return a list of {"path": object path, "parameters": {}}
    def get(self, path, silent=False, timeout=DEFAULT_TIMEOUT):
        return self.json_request("GET", f"serviceElements/{path}", None, silent, timeout)


    ### Get several resources at once - return a list of {"requested_path", "status", "response"}
    def get_batch(self, paths, silent=False, timeout=DEFAULT_TIMEOUT):
        return self.json_request("POST", "seBatch", [{"action": "Get", "path": p} for p in paths], silent, timeout)


    ### Execute a command - e.g. "Device.Reboot()"
    def command(self, name, args=None, silent=False, timeout=DEFAULT_TIMEOUT):
        return self.json_request("POST", "commands",
                                 {"command": name, "commandKey": "", "sendresp": True, "inputArgs": args or {}},
                                 silent, timeout)


    ### Send service request - generic entry point, same signature as LmSession
    # Methods are only METHOD_GET & METHOD_COMMAND, sysbus calls are refused
    def request(self, service, method=METHOD_GET, args=None, get=False, silent=False, timeout=DEFAULT_TIMEOUT):
        if method == METHOD_GET:
            return self.get(service, silent, timeout)
        if method == METHOD_COMMAND:
            return self.command(service, args, silent, timeout)
        return {"error": 5, "description": "Call not supported by prplOS devices", "info": f"{service}:{method}"}


    # ################################ Events (SSE) ################################

    ### Open the event stream - return True if successful
    # The stream ID is generated by the client. Give resume=True to restart from last received event.
    def open_event_stream(self, resume=False, read_timeout=None):
        last_event_id = self._last_event_id if resume else None
        stream_id = self._stream_id if resume else None
        self.close_event_stream()

        if stream_id is None:
            stream_id = str(uuid.uuid4())
        path = f"events/{stream_id}"
        if last_event_id is not None:
            path += f"?lastEventId={last_event_id}"

        # Connection timeout is standard, but by default wait forever for the events
        try:
            r = self.http_request("GET", path, timeout=(DEFAULT_TIMEOUT + LmSession.TimeoutMargin, read_timeout),
                                  accept="text/event-stream", stream=True)
        except Exception as e:
            LmTools.error(f"Cannot open event stream: {e}")
            return False
        if (r is None) or (not r.ok):
            LmTools.error(f"Cannot open event stream: {'no session' if r is None else f'HTTP {r.status_code}'}")
            return False

        self._stream_id = stream_id
        self._event_stream = r
        self._event_socket = getattr(getattr(r.raw, "_connection", None), "sock", None)
        return True


    ### Close the event stream - also ends read_events() if running in another thread
    def close_event_stream(self):
        stream = self._event_stream
        sock = self._event_socket
        self._event_stream = None
        self._event_socket = None
        self._stream_id = None
        self._last_event_id = None
        # Close the socket itself first, otherwise closing the stream would wait for the next event if another
        # thread is reading. Shutdown is enough to wake up the reader on Linux & MacOS, but not on Windows.
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                fd = sock.detach()
                if fd != -1:
                    socket.close(fd)
            except OSError as e:
                LmTools.log_debug(1, f"Event socket close failed: {e}")
        if stream is not None:
            try:
                stream.close()
            except Exception as e:
                LmTools.log_debug(1, f"Event stream close failed: {e}")


    ### Subscribe to events of a resource - return subscription ID, or None if failed
    # The event stream must be opened first
    def subscribe_event(self, path, notification="ValueChange"):
        if self._stream_id is None:
            LmTools.error("Cannot subscribe to events: no event stream.")
            return None
        subs_id = f"{path}@@{notification}"
        r = self.json_request("POST", f"events/{self._stream_id}",
                              {"subs-id": subs_id, "path": path, "notifications": [notification]})
        if isinstance(r, dict) and ("error" in r):
            LmTools.error(f"Cannot subscribe to {subs_id}: {r.get('description')}")
            return None
        return subs_id


    ### Unsubscribe from events - return True if successful
    def unsubscribe_event(self, subs_id):
        if self._stream_id is None:
            return False
        r = self.json_request("DELETE", f"events/{self._stream_id}/{subs_id}")
        return not (isinstance(r, dict) and ("error" in r))


    ### Read events - blocking generator to iterate from a dedicated thread, ends when the stream is closed
    # Yield {"id", "event", "data"}: event is the subscription ID or "heart-beat", data is decoded if JSON
    def read_events(self):
        stream = self._event_stream
        if stream is None:
            return

        event_id = None
        name = None
        data = []
        try:
            for line in stream.iter_lines(chunk_size=1):
                line = line.decode("utf-8", errors="replace")

                # An empty line ends the event
                if not line:
                    if (name is not None) or data:
                        if event_id is not None:
                            self._last_event_id = event_id
                        yield {"id": event_id, "event": name or "message", "data": self.decode_event_data(data)}
                    name = None
                    data = []
                    continue

                # Comments start with a colon and get an empty field name
                field, _, value = line.partition(":")
                value = value.removeprefix(" ")
                if field == "id":
                    event_id = value
                elif field == "event":
                    name = value
                elif field == "data":
                    data.append(value)
        except Exception as e:
            # Closing the stream from another thread raises various exceptions here
            if self._event_stream is stream:
                LmTools.error(f"Event stream interrupted: {e}")


    ### Decode event data
    @staticmethod
    def decode_event_data(lines):
        text = "\n".join(lines)
        try:
            return json.loads(text)
        except ValueError:
            return text


    # ################################ Tools ################################

    ### Get basic device infos without being signed - return None if not a prplOS device
    @staticmethod
    def get_device_info_nosign(url):
        url = LmSession.resolve_url(url)
        try:
            r = requests.get(f"{url}serviceElements/Device.DeviceInfo.",
                             headers={"Accept": "*/*"},
                             timeout=SCAN_TIMEOUT + LmSession.TimeoutMargin)
            d = r.json()[0]["parameters"] if r.ok else None
        except Exception as e:
            LmTools.log_debug(1, f"No prplOS device detected at {url}: {e}")
            return None
        return d if isinstance(d, dict) else None
