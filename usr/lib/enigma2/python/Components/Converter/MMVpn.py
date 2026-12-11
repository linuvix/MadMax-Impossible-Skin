from os import path, popen, listdir
from Components.Converter.Converter import Converter
from Components.Element import cached


class MMVpn(Converter):
    VPNLOAD = 0

    def __init__(self, type):
        Converter.__init__(self, type)
        if type == 'vpn':
            self.type = self.VPNLOAD

    @cached
    def getBoolean(self):
        tun_vpn = False
        try:
            if "openvpn" in str(listdir("/var/run")):
                out = popen("ip tuntap show").read().split()
                if out and 'tun0:' in out[0]:
                    tun_vpn = True
        except Exception:
            pass
        try:
            if path.exists("/var/run/resolvconf/interfaces"):
                if "wg0" in str(listdir("/var/run/resolvconf/interfaces")):
                    out = popen("wg show").read().split()
                    if out and "handshake:" in out:
                        tun_vpn = True
        except Exception:
            pass
        return tun_vpn

    boolean = property(getBoolean)

    def changed(self, what):
        Converter.changed(self, what)
