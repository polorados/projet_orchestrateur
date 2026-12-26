import json
import re
import sys
from pathlib import Path

# constants.py est à la racine du dépôt, un niveau au-dessus de sdwlab/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from constants import INTENT_FILE, LAB

FRR_IMAGE = "quay.io/frrouting/frr:10.0.1"
HOST_IMAGE = "alpine:latest"
CONTROLLER_IMAGE = "sdwan-controller"

ROUTERS = ["isp1", "isp2", "isp3", "isp4", "isp5", "edge-a", "edge-b", "edge-c", "edge-d", "edge-e"]
HOSTS = ["host-a", "host-b", "host-c", "host-d", "host-e"]

ROOT = Path(__file__).resolve().parent

TOPOLOGY = f"""\
name: {LAB}

topology:
  nodes:
    isp1:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - isp1/daemons:/etc/frr/daemons
        - isp1/frr.conf:/etc/frr/frr.conf

    isp2:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - isp2/daemons:/etc/frr/daemons
        - isp2/frr.conf:/etc/frr/frr.conf
    
    isp3:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - isp3/daemons:/etc/frr/daemons
        - isp3/frr.conf:/etc/frr/frr.conf

    isp4:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - isp4/daemons:/etc/frr/daemons
        - isp4/frr.conf:/etc/frr/frr.conf

    isp5:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - isp5/daemons:/etc/frr/daemons
        - isp5/frr.conf:/etc/frr/frr.conf

    edge-a:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - edge-a/daemons:/etc/frr/daemons
        - edge-a/frr.conf:/etc/frr/frr.conf

    edge-b:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - edge-b/daemons:/etc/frr/daemons
        - edge-b/frr.conf:/etc/frr/frr.conf

    edge-c:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - edge-c/daemons:/etc/frr/daemons
        - edge-c/frr.conf:/etc/frr/frr.conf
    
    edge-d:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - edge-d/daemons:/etc/frr/daemons
        - edge-d/frr.conf:/etc/frr/frr.conf

    edge-e:
      kind: linux
      image: {FRR_IMAGE}
      binds:
        - edge-e/daemons:/etc/frr/daemons
        - edge-e/frr.conf:/etc/frr/frr.conf

    host-a:
      kind: linux
      image: {HOST_IMAGE}

    host-b:
      kind: linux
      image: {HOST_IMAGE}

    host-c:
      kind: linux
      image: {HOST_IMAGE}
    
    host-d:
      kind: linux
      image: {HOST_IMAGE}
    
    host-e:
      kind: linux
      image: {HOST_IMAGE}
    
    controller:
      kind: linux
      image: {CONTROLLER_IMAGE}
      cmd: sleep infinity   # main.py est encore vide : garde le conteneur en vie

  links:
    - endpoints: ["edge-a:eth1", "isp1:eth1"]
    - endpoints: ["edge-a:eth2", "isp2:eth1"]
    - endpoints: ["edge-a:eth3", "isp5:eth1"]
    - endpoints: ["edge-b:eth1", "isp2:eth2"]
    - endpoints: ["edge-b:eth2", "isp3:eth1"]
    - endpoints: ["edge-b:eth3", "isp4:eth1"]
    - endpoints: ["edge-c:eth1", "isp2:eth3"]
    - endpoints: ["edge-c:eth2", "isp3:eth2"]
    - endpoints: ["edge-c:eth3", "isp4:eth2"]
    - endpoints: ["edge-d:eth1", "isp5:eth2"]
    - endpoints: ["edge-e:eth1", "isp1:eth2"]
    - endpoints: ["edge-e:eth2", "isp4:eth3"]
    - endpoints: ["edge-e:eth3", "isp5:eth3"]

    - endpoints: ["host-a:eth1", "edge-a:eth4"]
    - endpoints: ["host-b:eth1", "edge-b:eth4"]
    - endpoints: ["host-c:eth1", "edge-c:eth4"]
    - endpoints: ["host-d:eth1", "edge-c:eth5"]
    - endpoints: ["host-e:eth1", "edge-d:eth2"]
    - endpoints: ["host-e:eth2", "edge-e:eth4"]

    - endpoints: ["isp1:eth3", "isp2:eth4"]
    - endpoints: ["isp1:eth4", "isp4:eth4"]
    - endpoints: ["isp1:eth5", "isp5:eth4"]
    - endpoints: ["isp2:eth5", "isp3:eth3"]
    - endpoints: ["isp2:eth6", "isp4:eth5"]
    - endpoints: ["isp3:eth4", "isp4:eth6"]
    - endpoints: ["isp3:eth5", "isp5:eth5"]
    - endpoints: ["isp4:eth7", "isp5:eth6"]

    - endpoints: ["controller:eth1", "edge-a:eth10"]
    - endpoints: ["controller:eth2", "edge-b:eth10"]
    - endpoints: ["controller:eth3", "edge-c:eth10"]
    - endpoints: ["controller:eth4", "edge-d:eth10"]
    - endpoints: ["controller:eth5", "edge-e:eth10"]
"""

BGP_CONFIGS = {
    "isp1": """
frr defaults traditional
hostname isp1
no ipv6 forwarding
!
interface eth1
 ip address 10.0.1.1/30
!
interface eth2
 ip address 10.0.11.1/30
!
interface eth3
 ip address 10.0.0.1/30
!
interface eth4
 ip address 10.0.14.1/30
!
interface eth5
 ip address 10.0.15.1/30
!
interface lo
 ip address 10.10.10.1/32
!
router bgp 65001
 bgp router-id 10.10.10.1
 no bgp ebgp-requires-policy
 neighbor 10.0.1.2 remote-as 65101
 neighbor 10.0.11.2 remote-as 65105
 neighbor 10.0.0.2 remote-as 65002
 neighbor 10.0.14.2 remote-as 65004
 neighbor 10.0.15.2 remote-as 65005
 !
 address-family ipv4 unicast
  network 10.10.10.1/32
  network 10.0.0.0/30
  network 10.0.1.0/30
  network 10.0.11.0/30
  network 10.0.14.0/30
  network 10.0.15.0/30
 exit-address-family
!
line vty
!
""",

    "isp2": """
frr defaults traditional
hostname isp2
no ipv6 forwarding
!
interface eth1
 ip address 10.0.2.1/30
!
interface eth2
 ip address 10.0.4.1/30
!
interface eth3
 ip address 10.0.6.1/30
!
interface eth4
 ip address 10.0.0.2/30
!
interface eth5
 ip address 10.0.16.1/30
!
interface eth6
 ip address 10.0.17.1/30
!
interface lo
 ip address 10.10.10.2/32
!
router bgp 65002
 bgp router-id 10.10.10.2
 no bgp ebgp-requires-policy
 neighbor 10.0.2.2 remote-as 65101
 neighbor 10.0.4.2 remote-as 65102
 neighbor 10.0.6.2 remote-as 65103
 neighbor 10.0.0.1 remote-as 65001
 neighbor 10.0.16.2 remote-as 65003
 neighbor 10.0.17.2 remote-as 65004
 !
 address-family ipv4 unicast
  network 10.10.10.2/32
  network 10.0.0.0/30
  network 10.0.2.0/30
  network 10.0.4.0/30
  network 10.0.6.0/30
  network 10.0.16.0/30
  network 10.0.17.0/30
 exit-address-family
!
line vty
!
""",

    "isp3": """
frr defaults traditional
hostname isp3
no ipv6 forwarding
!
interface eth1
 ip address 10.0.5.1/30
!
interface eth2
 ip address 10.0.8.1/30
!
interface eth3
 ip address 10.0.16.2/30
!
interface eth4
 ip address 10.0.18.1/30
!
interface eth5
 ip address 10.0.19.1/30
!
interface lo
 ip address 10.10.10.3/32
!
router bgp 65003
 bgp router-id 10.10.10.3
 no bgp ebgp-requires-policy
 neighbor 10.0.5.2 remote-as 65102
 neighbor 10.0.8.2 remote-as 65103
 neighbor 10.0.16.1 remote-as 65002
 neighbor 10.0.18.2 remote-as 65004
 neighbor 10.0.19.2 remote-as 65005
 !
 address-family ipv4 unicast
  network 10.10.10.3/32
  network 10.0.5.0/30
  network 10.0.8.0/30
  network 10.0.16.0/30
  network 10.0.18.0/30
  network 10.0.19.0/30
 exit-address-family
!
line vty
!
""",

    "isp4": """
frr defaults traditional
hostname isp4
no ipv6 forwarding
!
interface eth1
 ip address 10.0.7.1/30
!
interface eth2
 ip address 10.0.9.1/30
!
interface eth3
 ip address 10.0.12.1/30
!
interface eth4
 ip address 10.0.14.2/30
!
interface eth5
 ip address 10.0.17.2/30
!
interface eth6
 ip address 10.0.18.2/30
!
interface eth7
 ip address 10.0.20.1/30
!
interface lo
 ip address 10.10.10.4/32
!
router bgp 65004
 bgp router-id 10.10.10.4
 no bgp ebgp-requires-policy
 neighbor 10.0.7.2 remote-as 65102
 neighbor 10.0.9.2 remote-as 65103
 neighbor 10.0.12.2 remote-as 65105
 neighbor 10.0.14.1 remote-as 65001
 neighbor 10.0.17.1 remote-as 65002
 neighbor 10.0.18.1 remote-as 65003
 neighbor 10.0.20.2 remote-as 65005
 !
 address-family ipv4 unicast
  network 10.10.10.4/32
  network 10.0.7.0/30
  network 10.0.9.0/30
  network 10.0.12.0/30
  network 10.0.14.0/30
  network 10.0.17.0/30
  network 10.0.18.0/30
  network 10.0.20.0/30
 exit-address-family
!
line vty
!
""",

    "isp5": """
frr defaults traditional
hostname isp5
no ipv6 forwarding
!
interface eth1
 ip address 10.0.3.1/30
!
interface eth2
 ip address 10.0.10.1/30
!
interface eth3
 ip address 10.0.13.1/30
!
interface eth4
 ip address 10.0.15.2/30
!
interface eth5
 ip address 10.0.19.2/30
!
interface eth6
 ip address 10.0.20.2/30
!
interface lo
 ip address 10.10.10.5/32
!
router bgp 65005
 bgp router-id 10.10.10.5
 no bgp ebgp-requires-policy
 neighbor 10.0.3.2 remote-as 65101
 neighbor 10.0.10.2 remote-as 65104
 neighbor 10.0.13.2 remote-as 65105
 neighbor 10.0.15.1 remote-as 65001
 neighbor 10.0.19.1 remote-as 65003
 neighbor 10.0.20.1 remote-as 65004
 !
 address-family ipv4 unicast
  network 10.10.10.5/32
  network 10.0.3.0/30
  network 10.0.10.0/30
  network 10.0.13.0/30
  network 10.0.15.0/30
  network 10.0.19.0/30
  network 10.0.20.0/30
 exit-address-family
!
line vty
!
""",

    "edge-a": """
frr defaults traditional
hostname edge-a
no ipv6 forwarding
!
interface eth1
 ip address 10.0.1.2/30
!
interface eth2
 ip address 10.0.2.2/30
!
interface eth3
 ip address 10.0.3.2/30
!
interface eth4
 ip address 192.168.1.1/24
!
interface eth10
 ip address 1.1.1.1/30
!
interface lo
 ip address 10.10.10.11/32
!
bgp as-path access-list LOCAL-ONLY permit ^$
!
route-map EXPORT-LOCAL permit 10
 match as-path LOCAL-ONLY
!
router bgp 65101
 bgp router-id 10.10.10.11
 no bgp ebgp-requires-policy
 neighbor 10.0.1.1 remote-as 65001
 neighbor 10.0.2.1 remote-as 65002
 neighbor 10.0.3.1 remote-as 65005
 !
 address-family ipv4 unicast
  network 10.10.10.11/32
  network 10.0.1.0/30
  network 10.0.2.0/30
  network 10.0.3.0/30
  network 1.1.1.0/30
  network 192.168.1.0/24
  neighbor 10.0.1.1 route-map EXPORT-LOCAL out
  neighbor 10.0.2.1 route-map EXPORT-LOCAL out
  neighbor 10.0.3.1 route-map EXPORT-LOCAL out
 exit-address-family
!
line vty
!
""",

    "edge-b": """
frr defaults traditional
hostname edge-b
no ipv6 forwarding
!
interface eth1
 ip address 10.0.4.2/30
!
interface eth2
 ip address 10.0.5.2/30
!
interface eth3
 ip address 10.0.7.2/30
!
interface eth4
 ip address 192.168.2.1/24
!
interface eth10
 ip address 2.2.2.1/30
!
interface lo
 ip address 10.10.10.12/32
!
bgp as-path access-list LOCAL-ONLY permit ^$
!
route-map EXPORT-LOCAL permit 10
 match as-path LOCAL-ONLY
!
router bgp 65102
 bgp router-id 10.10.10.12
 no bgp ebgp-requires-policy
 neighbor 10.0.4.1 remote-as 65002
 neighbor 10.0.5.1 remote-as 65003
 neighbor 10.0.7.1 remote-as 65004
 !
 address-family ipv4 unicast
  network 10.10.10.12/32
  network 10.0.4.0/30
  network 10.0.5.0/30
  network 10.0.7.0/30
  network 192.168.2.0/24
  neighbor 10.0.4.1 route-map EXPORT-LOCAL out
  neighbor 10.0.5.1 route-map EXPORT-LOCAL out
  neighbor 10.0.7.1 route-map EXPORT-LOCAL out
 exit-address-family
!
line vty
!
""",

    "edge-c": """
frr defaults traditional
hostname edge-c
no ipv6 forwarding
!
interface eth1
 ip address 10.0.6.2/30
!
interface eth2
 ip address 10.0.8.2/30
!
interface eth3
 ip address 10.0.9.2/30
!
interface eth4
 ip address 192.168.3.1/24
!
interface eth5
 ip address 192.168.4.1/24
!
interface eth10
 ip address 3.3.3.1/30
!
interface lo
 ip address 10.10.10.13/32
!
bgp as-path access-list LOCAL-ONLY permit ^$
!
route-map EXPORT-LOCAL permit 10
 match as-path LOCAL-ONLY
!
router bgp 65103
 bgp router-id 10.10.10.13
 no bgp ebgp-requires-policy
 neighbor 10.0.6.1 remote-as 65002
 neighbor 10.0.8.1 remote-as 65003
 neighbor 10.0.9.1 remote-as 65004
 !
 address-family ipv4 unicast
  network 10.10.10.13/32
  network 10.0.6.0/30
  network 10.0.8.0/30
  network 10.0.9.0/30
  network 192.168.3.0/24
  network 192.168.4.0/24
  neighbor 10.0.6.1 route-map EXPORT-LOCAL out
  neighbor 10.0.8.1 route-map EXPORT-LOCAL out
  neighbor 10.0.9.1 route-map EXPORT-LOCAL out
 exit-address-family
!
line vty
!
""",

    "edge-d": """
frr defaults traditional
hostname edge-d
no ipv6 forwarding
!
interface eth1
 ip address 10.0.10.2/30
!
interface eth2
 ip address 192.168.5.1/24
!
interface eth10
 ip address 4.4.4.1/30
!
interface lo
 ip address 10.10.10.14/32
!
bgp as-path access-list LOCAL-ONLY permit ^$
!
route-map EXPORT-LOCAL permit 10
 match as-path LOCAL-ONLY
!
router bgp 65104
 bgp router-id 10.10.10.14
 no bgp ebgp-requires-policy
 neighbor 10.0.10.1 remote-as 65005
 !
 address-family ipv4 unicast
  network 10.10.10.14/32
  network 10.0.10.0/30
  network 192.168.5.0/24
  neighbor 10.0.10.1 route-map EXPORT-LOCAL out
 exit-address-family
!
line vty
!
""",

    "edge-e": """
frr defaults traditional
hostname edge-e
no ipv6 forwarding
!
interface eth1
 ip address 10.0.11.2/30
!
interface eth2
 ip address 10.0.12.2/30
!
interface eth3
 ip address 10.0.13.2/30
!
interface eth4
 ip address 192.168.6.1/24
!
interface eth10
 ip address 5.5.5.1/30
!
interface lo
 ip address 10.10.10.15/32
!
bgp as-path access-list LOCAL-ONLY permit ^$
!
route-map EXPORT-LOCAL permit 10
 match as-path LOCAL-ONLY
!
router bgp 65105
 bgp router-id 10.10.10.15
 no bgp ebgp-requires-policy
 neighbor 10.0.11.1 remote-as 65001
 neighbor 10.0.12.1 remote-as 65004
 neighbor 10.0.13.1 remote-as 65005
 !
 address-family ipv4 unicast
  network 10.10.10.15/32
  network 10.0.11.0/30
  network 10.0.12.0/30
  network 10.0.13.0/30
  network 192.168.6.0/24
  neighbor 10.0.11.1 route-map EXPORT-LOCAL out
  neighbor 10.0.12.1 route-map EXPORT-LOCAL out
  neighbor 10.0.13.1 route-map EXPORT-LOCAL out
 exit-address-family
!
line vty
!
""",
}



# --- Routes de sonde -------------------------------------------------------------
# Chaque edge joint l'adresse WAN des autres edges par un ISP précis :
#   ip route <adresse de edge-c côté isp1>/32 <isp1 vu de edge-a> <interface vers isp1>
# Le trafic réel (LAN -> LAN) ne vise jamais ces adresses : seules les sondes sont concernées.
# Le /32 statique (distance 1) l'emporte sur la route BGP (/30, distance 20).
# L'interface est indispensable : sans elle, si le lien tombe, FRR résout la passerelle
# via la route par défaut de docker (eth0) et la sonde sort par le réseau de management.
# La route Null0 (distance 250) prend alors le relais : la sonde est perdue, le chemin
# est vu comme mort au lieu de passer par l'autre ISP.

def interfaces(config: str) -> dict:
    """IP (sans masque) -> interface, lus dans les blocs 'interface X / ip address Y'."""
    return {ip.split("/")[0]: name
            for name, ip in re.findall(r"^interface (\S+)\n ip address (\S+)", config, re.M)}


def probe_routes(intent: dict) -> list:
    """[(edge, cible, passerelle, interface, edge visé, isp), ...] tirés de intent.json."""
    asn, ips = intent["AS"], intent["IP"]
    edges = [r for r in ips if r.startswith("edge")]

    def address(router, peer):
        """IP de 'router' sur son lien vers 'peer'."""
        return next(c.split("/")[0] for c, p in ips[router].items() if p == peer)

    routes = []
    for edge in edges:
        ifaces = interfaces(BGP_CONFIGS[edge])
        for isp in [p for p in ips[edge].values() if p in asn and p != "controller"]:
            gateway, iface = address(isp, edge), ifaces[address(edge, isp)]
            for other in edges:
                if other != edge:
                    routes.append((edge, address(other, isp), gateway, iface, other, isp))
    return routes


PROBE_ROUTES = probe_routes(json.loads(INTENT_FILE.read_text()))

for _edge in {r[0] for r in PROBE_ROUTES}:
    _lines = "".join(
        f"ip route {target}/32 {gw} {iface}\nip route {target}/32 Null0 250\n"
        for edge, target, gw, iface, _, _ in PROBE_ROUTES if edge == _edge
    )
    assert BGP_CONFIGS[_edge].count("\nline vty\n") == 1
    BGP_CONFIGS[_edge] = BGP_CONFIGS[_edge].replace("\nline vty\n", "\n" + _lines + "!\nline vty\n")
