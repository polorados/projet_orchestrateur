#!/usr/bin/env python3
"""measure.py : mesure le RTT de chaque lien edge -> ISP.

Pour chaque edge, ping chaque voisin ISP depuis l'IP de l'edge sur ce lien.

Sortie (decide.py) :
    {"RTT_<time>": {"<ip source côté edge>": [rtt1, rtt2, ...], ...}}
    Un paquet perdu donne None dans la liste.
    Un edge injoignable (ssh/docker en échec) est absent : on ne sait rien de ses liens.

Deux modes :
    - ssh (défaut, depuis le conteneur controller) : ssh root@<ip mgmt de l'edge>
    - docker (--docker, depuis la machine qui héberge le lab) : docker exec

Usage :
    python3 measure.py | python3 decide.py
    python3 measure.py --docker -n 5
"""
import argparse
import json
import re
import shlex
import sys
import time

from constants import BATCH_SIZE, INTENT_FILE, docker_exec, ssh_exec

with INTENT_FILE.open() as file:
    data = json.load(file)

ASN = data["AS"]
IPS = data["IP"]

# Une ligne par réponse reçue : "64 bytes from 10.0.1.1: seq=0 ttl=64 time=0.611 ms"
# Permet de récupérer le numéro de séquence et le RTT. Les paquets perdus n'ont pas de ligne.
REPLY = re.compile(r"seq=(\d+) .*time=([\d.]+) ms")


def peer_ip(router: str, peer: str) -> str | None:
    """IP de 'peer' sur le lien qui le relie à 'router'."""
    return next((c.split("/")[0] for c, r in IPS.get(peer, {}).items() if r == router), None)


def mgmt_ip(router: str) -> str:
    """IP de l'edge sur son lien vers le controller (ex. edge-a -> 1.1.1.1)."""
    return next(c.split("/")[0] for c, peer in IPS[router].items() if peer == "controller")


def wan_links(router: str) -> list[tuple[str, str]]:
    """(IP source sur l'edge, IP du voisin ISP) pour chaque lien vers un routeur BGP.

    Exclut le lien controller et la loopback, qui ne sont pas des chemins WAN.
    """
    links = []
    for cidr, peer in IPS[router].items():
        if peer in ("controller", "loopback") or peer not in ASN:
            continue
        dst = peer_ip(router, peer)
        if dst:
            links.append((cidr.split("/")[0], dst))
    return links


def parse_ping(output: str, count: int) -> list[float | None]:
    """Un RTT par paquet envoyé, None pour chaque paquet perdu."""
    rtts = [None] * count
    for seq, rtt in REPLY.findall(output):
        if int(seq) < count:
            rtts[int(seq)] = float(rtt)
    return rtts


class EdgeUnreachable(Exception):
    """Le ping n'a pas pu être lancé sur l'edge (à ne pas confondre avec une perte)."""


def ping_from(router: str, src: str, dst: str, count: int, use_docker: bool) -> list[float | None]:
    args = ["ping", "-I", src, "-c", str(count), "-W", "2", dst]
    if use_docker:
        result = docker_exec(router, *args, check=False)
    else:
        result = ssh_exec(mgmt_ip(router), shlex.join(args), check=False)
    # Dès que ping démarre il affiche "PING ...", même si le lien est coupé.
    # Le code retour ne suffit pas : 1 = paquets perdus OU conteneur absent.
    if not result.stdout.startswith("PING "):
        raise EdgeUnreachable(result.stderr.strip() or f"code retour {result.returncode}")
    return parse_ping(result.stdout, count)


def send_full_rtt_probe(batch_size: int = BATCH_SIZE, use_docker: bool = False) -> dict:
    """
    {
        "RTT_1797169315.36": {
            "10.0.1.2": [0.110, 0.059, 0.069],
            "10.0.2.2": [0.150, null, 0.061],
            "10.0.3.2": [0.095, 0.070, 0.126]
        }
    }
    """
    name = f"RTT_{time.time()}"
    measurements = {name: {}}

    for router in IPS:
        if not router.startswith("edge"):
            continue
        try:
            rtts = {src: ping_from(router, src, dst, batch_size, use_docker)
                    for src, dst in wan_links(router)}
        except EdgeUnreachable as e:
            print(f"[{router}] injoignable, ignoré : {e}", file=sys.stderr)
            continue
        measurements[name].update(rtts)

    return measurements


def main():
    if __doc__:
        p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    else:
        p = argparse.ArgumentParser()
    p.add_argument("-n", "--count", type=int, default=BATCH_SIZE, help="pings par lien")
    p.add_argument("--docker", action="store_true", help="docker exec au lieu de ssh")
    args = p.parse_args()
    print(json.dumps(send_full_rtt_probe(args.count, args.docker), indent=2))


if __name__ == "__main__":
    main()
