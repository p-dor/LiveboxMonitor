### Livebox Monitor tools module ###

import datetime
from email.message import EmailMessage
from email.utils import formatdate
import re
import smtplib
import ssl
import sys

from dateutil import tz

from LiveboxMonitor.lang.LmLanguages import get_tools_label as lx


# ################################ VARS & DEFS ################################

# Debug verbosity
verbosity = 1

# SMTP Timeout
SMTP_TIMEOUT = 5

# Regular expressions - https://ihateregex.io/
MAC_RS = r"(?:[0-9A-Fa-f]{2}[:-]){5}(?:[0-9A-Fa-f]{2})"
IPv4_RS = r"(\b25[0-5]|\b2[0-4][0-9]|\b[01]?[0-9][0-9]?)(\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)){3}"
IPv4Pfix_RS = r"((25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])\.){3}(25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])(\/(3[0-2]|[12]?[0-9]))?"
IPv6_RS = (r"(([0-9a-fA-F]{1,4}:){7,7}[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,7}:|"
           r"([0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,5}(:[0-9a-fA-F]{1,4}){1,2}|"
           r"([0-9a-fA-F]{1,4}:){1,4}(:[0-9a-fA-F]{1,4}){1,3}|([0-9a-fA-F]{1,4}:){1,3}(:[0-9a-fA-F]{1,4}){1,4}|"
           r"([0-9a-fA-F]{1,4}:){1,2}(:[0-9a-fA-F]{1,4}){1,5}|[0-9a-fA-F]{1,4}:((:[0-9a-fA-F]{1,4}){1,6})|"
           r":((:[0-9a-fA-F]{1,4}){1,7}|:)|fe80:(:[0-9a-fA-F]{0,4}){0,4}%[0-9a-zA-Z]{1,}|"
           r"::(ffff(:0{1,4}){0,1}:){0,1}((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|"
           r"1{0,1}[0-9]){0,1}[0-9])|([0-9a-fA-F]{1,4}:){1,4}:((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.)"
           r"{3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9]))")
IPv6Pfix_RS = (r"(?:(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}|(?:[0-9A-Fa-f]{1,4}:){1,7}:|(?:[0-9A-Fa-f]{1,4}:){1,6}:[0-9A-Fa-f]{1,4}|"
               r"(?:[0-9A-Fa-f]{1,4}:){1,5}(:[0-9A-Fa-f]{1,4}){1,2}|(?:[0-9A-Fa-f]{1,4}:){1,4}(:[0-9A-Fa-f]{1,4}){1,3}|"
               r"(?:[0-9A-Fa-f]{1,4}:){1,3}(:[0-9A-Fa-f]{1,4}){1,4}|(?:[0-9A-Fa-f]{1,4}:){1,2}(:[0-9A-Fa-f]{1,4}){1,5}|"
               r"[0-9A-Fa-f]{1,4}:((:[0-9A-Fa-f]{1,4}){1,6})|:(?:(:[0-9A-Fa-f]{1,4}){1,7}|:)|fe80:(:[0-9A-Fa-f]{0,4}){0,4}%[0-9a-zA-Z]{1,}|"
               r"::(ffff(:0{1,4}){0,1}:){0,1}((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])|"
               r"([0-9A-Fa-f]{1,4}:){1,4}:((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9]))"
               r"(?:\/(?:12[0-8]|1[0-1][0-9]|[1-9][0-9]|[0-9]))?")
PORT_RS = r"^(0|[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])$"
PORT_RANGE_RS = (r"^(0|[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])-"
                 r"(0|[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])$")
PORT_LIST_RS = (r"^(?:(?:0|[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])"
                r"(?:-(?:0|[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5]))?)"
                r"(?:,(?:(?:0|[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])"
                r"(?:-(?:0|[1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5]))?))*$")
EMAIL_RS = r"[^@ \t\r\n]+@[^@ \t\r\n]+\.[^@ \t\r\n]+"
PHONENB_RS = r"^(\+?\d{1,3}[-.\s]?)?(\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}$"
HHMM_RS = r"^([01][0-9]|2[0-3]):[0-5][0-9]|24:00$"

# Useful objects
MAC_RE = re.compile(MAC_RS)
IPv4_RE = re.compile(f"^{IPv4_RS}$")
IPv4Pfix_RE = re.compile(f"^{IPv4Pfix_RS}$")
IPv6_RE = re.compile(f"^{IPv6_RS}$")
IPv6Pfix_RE = re.compile(f"^{IPv6Pfix_RS}$")
PORT_RE = re.compile(PORT_RS)
PORT_RANGE_RE = re.compile(PORT_RANGE_RS)
PORT_LIST_RE = re.compile(PORT_LIST_RS)
EMAIL_RE = re.compile(EMAIL_RS)


# ################################ Tools ################################

### Set verbosity
def set_verbosity(level):
    global verbosity
    verbosity = level


### Get verbosity
def get_verbosity():
    return verbosity


### Debug logging according to level
def log_debug(level, *args):
    if verbosity >= level:
        sys.stderr.write(f"###DEBUG-L{level}: {' '.join(args)}\n")


### Output error on stderr
def error(*args, **kwargs):
    print("###ERROR:", *args, file=sys.stderr, **kwargs)


### Extract firt found numerical from any string
def extract_int_from_string(string):
    match = re.search(r'\d+', string)
    if match:
        return int(match.group())
    return None


### Extract a valid MAC Addr from any string
def extract_mac_addr_from_string(string):
    match = re.search(MAC_RE, string)
    if match:
        return match.group(0)
    return ""


### Check if valid MAC address
def is_mac_addr(string):
    return re.fullmatch(MAC_RE, string) is not None


### Check if valid IPv4 address
def is_ipv4(string):
    return re.fullmatch(IPv4_RE, string) is not None


### Check if valid IPv4 address or IPv4 prefix
def is_ipv4_pfix(string):
    return re.fullmatch(IPv4Pfix_RE, string) is not None


### Check if valid IPv6 address
def is_ipv6(string):
    return re.fullmatch(IPv6_RE, string) is not None


### Check if valid IPv6 address or IPv6 prefix
def is_ipv6_pfix(string):
    return re.fullmatch(IPv6Pfix_RE, string) is not None


### Check if valid TCP/UDP port or ports range or list of ports/ranges
def is_tcp_udp_port(string, list_mode=False):
    if list_mode:
        return re.fullmatch(PORT_LIST_RE, string) is not None
    return re.fullmatch(PORT_RANGE_RE, string) is not None


### Check if valid phone number
def is_phone_nb(string):
    return bool(re.match(PHONENB_RS, string))


### Cleanup URL
def clean_url(url):
    n = len(url)
    if n:
        if not url[n - 1] == "/":
            url += "/"
        if not url.startswith("http://") and not url.startswith("https://"):
            url = "http://" + url
    return url


### Determine device IPv4 address info from IPv4 list, return the struct, none if nothing found
def determine_ip(device):
    if device is not None:
        # Retrieve the list
        ipv4_list = device.get("IPv4Address", [])

        # If only one, return it
        if len(ipv4_list) == 1:
            return ipv4_list[0]

        # Retrieve the reference IP address, but it can be an IPv6
        ref_ip = device.get("IPAddress")
        if ref_ip is not None:
            if not is_ipv4(ref_ip):
                ref_ip = None

        # If there is no ref, return the first reachable address, otherwise the first
        if ref_ip is None:
            for i in ipv4_list:
                if i.get("Status", "") == "reachable":
                    return i
            if len(ipv4_list) > 1:
                return ipv4_list[0]

        # If we have a ref, search for it in the list
        else:
            for i in ipv4_list:
                if ref_ip == i.get("Address", ""):
                    return i

            # If nothing found, build artificially a struct
            return {"Address": ref_ip,
                    "Status": "",
                    "Reserved": False}

    return None


### Send an email, returns true if successful
def send_email(email_setup, subject, message):
    # Create a text/plain message
    m = EmailMessage()
    m["From"] = email_setup["From"]
    m["To"] = email_setup["To"]
    m["Date"] = formatdate(localtime=True)
    m["Subject"] = email_setup["Prefix"] + subject

    # Message body
    try:
        m.set_content(message)
    except Exception as e:
        error(f"Cannot set email content. Error: {e}")
        return False

    # Create a session
    s = None
    try:
        if email_setup["TLS"]:
            s = smtplib.SMTP(email_setup["Server"], email_setup["Port"], timeout=SMTP_TIMEOUT)
            s.starttls(context=ssl.create_default_context())
        elif email_setup["SSL"]:
            s = smtplib.SMTP_SSL(email_setup["Server"], email_setup["Port"], timeout=SMTP_TIMEOUT, context=ssl.create_default_context())
        else:
            s = smtplib.SMTP(email_setup["Server"], email_setup["Port"], timeout=SMTP_TIMEOUT)
    except Exception as e:
        error(f"Cannot setup email session. Error: {e}")
        if s is not None:
            try:
                s.quit()
            except Exception:
                pass
        return False

    # Authenticate if necessary
    if email_setup["Authentication"]:
        try:
            s.login(email_setup["User"], email_setup["Password"])
        except Exception as e:
            error(f"Authentication to SMTP server failed. Error: {e}")
            try:
                s.quit()
            except Exception:
                pass
            return False

    # Send the message
    try:
        s.send_message(m)
    except Exception as e:
        error(f"Cannot send email. Error: {e}")
        try:
            s.quit()
        except Exception:
            pass
        return False

    s.quit()
    return True


# ################################ Formatting Tools ################################

### Format number of bytes
def fmt_bytes(bytes_nb, suffix="B"):
    for unit in ["", "K", "M", "G", "T", "P", "E", "Z"]:
        if abs(bytes_nb) < 1024.0:
            return f"{bytes_nb:3.1f} {unit}{suffix}"
        bytes_nb /= 1024.0
    return f"{bytes_nb:.1f} Y{suffix}"


### Format a transmission rate given in bytes per second, displayed in bytes or bits per second
#   Bytes use binary multiples (1024) like fmt_bytes(), bits use decimal multiples (1000) like network speeds
def fmt_rate(bytes_per_sec, in_bits=False):
    if not in_bits:
        return fmt_bytes(bytes_per_sec) + "/s"

    bits_per_sec = bytes_per_sec * 8
    for unit in ["", "K", "M", "G", "T", "P", "E", "Z"]:
        if abs(bits_per_sec) < 1000.0:
            return f"{bits_per_sec:3.1f} {unit}bps"
        bits_per_sec /= 1000.0
    return f"{bits_per_sec:.1f} Ybps"


### Format boolean value
def fmt_bool(bool_val):
    if bool_val is None:
        return ""
    if bool_val:
        return lx("True")
    return lx("False")


### Format integer value
def fmt_int(int_val):
    if int_val is None:
        return ""
    return str(int_val)


### Format a string with capitalize
def fmt_str_capitalize(string):
    if string is None:
        return ""
    return string.capitalize()


### Format a string in upper string
def fmt_str_upper(string):
    if string is None:
        return ""
    return string.upper()


### Format time
def fmt_time(seconds, no_zero=False):
    if seconds is None:
        return ""

    days = seconds // (24 * 3600)
    n = seconds % (24 * 3600)
    hours = n // 3600
    n %= 3600
    minutes = n // 60
    seconds = n % 60

    if no_zero:
        if days:
            return f"{days:02d}d {hours:02d}h {minutes:02d}m {seconds:02d}s"
        elif hours:
            return f"{hours:02d}h {minutes:02d}m {seconds:02d}s"
        elif minutes:
            return f"{minutes:02d}m {seconds:02d}s"
        elif seconds:
            return f"{seconds:02d}s"
        else:
            return ""
    else:
        return f"{days:02d}d {hours:02d}h {minutes:02d}m {seconds:02d}s"


### Format Livebox timestamps
def livebox_timestamp(timestamp, utc=True):
    try:
        if utc:
            return datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00")).replace(tzinfo = tz.tzutc()).astimezone(tz.tzlocal())
        else:
            return datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except Exception:
        return None


### Format a date time
def fmt_datetime(timestamp):
    return timestamp.strftime("%Y-%m-%d %H:%M:%S")


### Parse Livebox timestamp (UTC time by default)
def fmt_livebox_timestamp(timestamp, utc=True):
    if timestamp is None:
        return ""
    date_time = livebox_timestamp(timestamp, utc)
    if date_time is None:
        return ""
    return fmt_datetime(date_time)


### Format a unix epoch timestamp
def fmt_epoch_timestamp(timestamp):
    if timestamp is None:
        return ""
    date_time = datetime.datetime.fromtimestamp(timestamp)
    if date_time is None:
        return ""
    return fmt_datetime(date_time)
