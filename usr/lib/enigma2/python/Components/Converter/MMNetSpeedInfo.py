# -*- coding: utf-8 -*-

# This plugin is free software, you are allowed to
# modify it (if you keep the license),
# but you are not allowed to distribute/publish
# it without source code (this version and your modifications).
# This means you also have to distribute
# source code of your modifications.
#
#######################################################################
#
# NetSpeedInfo for VU+
# Coded by markusw (c) 2013
# www.vuplus-support.org
#
#######################################################################
import os
import socket
import fcntl
import struct
from Components.Label import Label
from Components.Converter.Converter import Converter
from Components.Element import cached
from Components.Converter.Poll import Poll


class MMNetSpeedInfo(Poll, Converter, object):
    RCL = 0
    TML = 1
    RCW = 2
    TMW = 3
    RCLT = 4
    TMLT = 5
    RCWT = 6
    TMWT = 7
    RCL_MB = 8
    TML_MB = 9
    RCW_MB = 10
    TMW_MB = 11
    RC = 12
    TM = 13
    RCT = 14
    TMT = 15
    RC_MB = 16
    TM_MB = 17
    NET_TYP = 18
    ERR_RCL = 19
    ERR_TML = 20
    DRO_RCL = 21
    DRO_TML = 22
    ERR_RCW = 23
    ERR_TMW = 24
    DRO_RCW = 25
    DRO_TMW = 26

    def __init__(self, type, update_interval=1000):
        Poll.__init__(self)
        self.poll_interval = 1000
        self.poll_enabled = True

        Converter.__init__(self, type)
        self.type = type

        mapping = {
            "RCL": self.RCL, "TML": self.TML, "RCW": self.RCW, "TMW": self.TMW,
            "RCLT": self.RCLT, "TMLT": self.TMLT, "RCWT": self.RCWT, "TMWT": self.TMWT,
            "RCL_MB": self.RCL_MB, "TML_MB": self.TML_MB, "RCW_MB": self.RCW_MB, "TMW_MB": self.TMW_MB,
            "RC": self.RC, "TM": self.TM, "RCT": self.RCT, "TMT": self.TMT,
            "RC_MB": self.RC_MB, "TM_MB": self.TM_MB, "NET_TYP": self.NET_TYP,
            "ERR_RCL": self.ERR_RCL, "ERR_TML": self.ERR_TML, "DRO_RCL": self.DRO_RCL, "DRO_TML": self.DRO_TML,
            "ERR_RCW": self.ERR_RCW, "ERR_TMW": self.ERR_TMW, "DRO_RCW": self.DRO_RCW, "DRO_TMW": self.DRO_TMW,
        }
        if isinstance(type, str) and type in mapping:
            self.type = mapping[type]

        # Counter variables
        self.lanreceivetotal = 0
        self.lantransmittotal = 0
        self.lanreceive = 0.0
        self.lantransmit = 0.0
        
        self.wlanreceivetotal = 0
        self.wlantransmittotal = 0
        self.wlanreceive = 0.0
        self.wlantransmit = 0.0

        # Active interface variables
        self.receive = 0.0
        self.transmit = 0.0
        self.receivetotal = 0
        self.transmittotal = 0
        self.nettyp = "NONE"
        
        self.first_run = True

        # Anti-Flicker (fade-out) variables
        self.last_rx = 0.0
        self.last_tx = 0.0
        self.fade_rx = 0
        self.fade_tx = 0

    def _get_ip_address(self, ifname):
        """Get the IP address of a specific interface."""
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            return socket.inet_ntoa(fcntl.ioctl(
                s.fileno(),
                0x8915,  # SIOCGIFADDR
                struct.pack('256s', ifname[:15].encode('utf-8'))
            )[20:24])
        except Exception:
            return None
        finally:
            s.close()

    @cached
    def getText(self):
        return self.updateNetSpeedInfoStatus()

    text = property(getText)

    def updateNetSpeedInfoStatus(self):
        try:
            netdev = {}
            try:
                with open("/proc/net/dev", "r") as f:
                    lines = f.readlines()
                for line in lines[2:]:
                    line = line.strip()
                    if not line or ":" not in line:
                        continue
                    ifname, data = line.split(":", 1)
                    ifname = ifname.strip()
                    fields = data.split()
                    if len(fields) >= 16:
                        netdev[ifname] = (int(fields[0]), int(fields[8])) # rx_bytes, tx_bytes
            except Exception:
                return ""

            has_lan = False
            has_wlan = False
            lan_ip = None
            wlan_ip = None
            lan_rx_bytes = 0
            lan_tx_bytes = 0
            wlan_rx_bytes = 0
            wlan_tx_bytes = 0

            for ifname, (rx, tx) in netdev.items():
                lname = ifname.lower()
                if lname.startswith("eth"):
                    has_lan = True
                    lan_rx_bytes += rx
                    lan_tx_bytes += tx
                    if not lan_ip: lan_ip = self._get_ip_address(ifname)
                elif lname.startswith(("ra", "wlan", "wifi", "wlp", "ath")):
                    has_wlan = True
                    wlan_rx_bytes += rx
                    wlan_tx_bytes += tx
                    if not wlan_ip: wlan_ip = self._get_ip_address(ifname)

            # On the very first run, only set the baseline (no false spike)
            if self.first_run:
                self.lanreceivetotal = lan_rx_bytes
                self.lantransmittotal = lan_tx_bytes
                self.wlanreceivetotal = wlan_rx_bytes
                self.wlantransmittotal = wlan_tx_bytes
                self.first_run = False
                return "0.00"

            # Calculate LAN (in bytes per second)
            if has_lan:
                delta_rx = lan_rx_bytes - self.lanreceivetotal
                delta_tx = lan_tx_bytes - self.lantransmittotal
                self.lanreceive = float(delta_rx) if delta_rx > 0 else 0.0
                self.lantransmit = float(delta_tx) if delta_tx > 0 else 0.0
                self.lanreceivetotal = lan_rx_bytes
                self.lantransmittotal = lan_tx_bytes

            # Calculate WLAN (in bytes per second)
            if has_wlan:
                delta_rx = wlan_rx_bytes - self.wlanreceivetotal
                delta_tx = wlan_tx_bytes - self.wlantransmittotal
                self.wlanreceive = float(delta_rx) if delta_rx > 0 else 0.0
                self.wlantransmit = float(delta_tx) if delta_tx > 0 else 0.0
                self.wlanreceivetotal = wlan_rx_bytes
                self.wlantransmittotal = wlan_tx_bytes

            # Determine active interface based on IP address
            if has_lan and lan_ip:
                self.nettyp = "LAN"
                self.receive = self.lanreceive
                self.transmit = self.lantransmit
                self.receivetotal = self.lanreceivetotal
                self.transmittotal = self.lantransmittotal
            elif has_wlan and wlan_ip:
                self.nettyp = "WLAN"
                self.receive = self.wlanreceive
                self.transmit = self.wlantransmit
                self.receivetotal = self.wlanreceivetotal
                self.transmittotal = self.wlantransmittotal
            else:
                self.nettyp = "NONE"

            # --- ANTI-FLICKER (FADE-OUT) LOGIC ---
            if self.receive > 10.0:
                self.last_rx = self.receive
                self.last_tx = self.transmit
                self.fade_rx = 2
                self.fade_tx = 2
            else:
                if self.fade_rx > 0:
                    self.receive = self.last_rx
                    self.transmit = self.last_tx
                    self.fade_rx -= 1
                    self.fade_tx -= 1
                else:
                    self.receive = 0.0
                    self.transmit = 0.0

            # Format output
            t = self.type
            
            # Single interfaces (in KB/s for backwards compatibility)
            if t == self.RCL: return "%3.2f" % (self.lanreceive / 1024.0)
            elif t == self.TML: return "%3.2f" % (self.lantransmit / 1024.0)
            elif t == self.RCW: return "%3.2f" % (self.wlanreceive / 1024.0)
            elif t == self.TMW: return "%3.2f" % (self.wlantransmit / 1024.0)
            
            # Combined (active) interface -> MB/s (divide by 1024*1024)
            elif t == self.RC: return "%3.2f" % (self.receive / (1024.0 * 1024.0))
            elif t == self.TM: return "%3.2f" % (self.transmit / (1024.0 * 1024.0))
            
            # Totals (in MB)
            elif t == self.RCLT: return "%d" % (self.lanreceivetotal // (1024*1024))
            elif t == self.TMLT: return "%d" % (self.lantransmittotal // (1024*1024))
            elif t == self.RCWT: return "%d" % (self.wlanreceivetotal // (1024*1024))
            elif t == self.TMWT: return "%d" % (self.wlantransmittotal // (1024*1024))
            elif t == self.RCT: return "%d" % (self.receivetotal // (1024*1024))
            elif t == self.TMT: return "%d" % (self.transmittotal // (1024*1024))
            
            # MB/s variants (specific)
            elif t == self.RCL_MB: return "%3.2f" % (self.lanreceive / (1024.0 * 1024.0))
            elif t == self.TML_MB: return "%3.2f" % (self.lantransmit / (1024.0 * 1024.0))
            elif t == self.RCW_MB: return "%3.2f" % (self.wlanreceive / (1024.0 * 1024.0))
            elif t == self.TMW_MB: return "%3.2f" % (self.wlantransmit / (1024.0 * 1024.0))
            
            # Active interface in MB/s with unit
            elif t == self.RC_MB: return "%3.2f MB/s" % (self.receive / (1024.0 * 1024.0))
            elif t == self.TM_MB: return "%3.2f MB/s" % (self.transmit / (1024.0 * 1024.0))
            
            elif t == self.NET_TYP: return "%s" % self.nettyp

            return ""
        except Exception as e:
            print("[MMNetSpeedInfo] ERROR:", e)
            return "ERR"

    def changed(self, what):
        if what[0] == self.CHANGED_POLL:
            # Clear the @cached cache before passing the update,
            # so the renderer always fetches the latest text.
            self.__dict__.pop("text", None)
            Converter.changed(self, what)
