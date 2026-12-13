#!/usr/bin/env python3
"""measure.py : mesure le RTT de chaque lien edge -> ISP.

Pour chaque edge, ping chaque voisin ISP depuis l'IP de l'edge sur ce lien.

Sortie (decide.py) :
    {"RTT_<time>": {"<ip source côté edge>": [rtt1, rtt2, ...], ...}}
    Un paquet perdu donne None dans la liste.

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


def ping_from(router: str, src: str, dst: str, count: int, use_docker: bool) -> list[float | None]:
    args = ["ping", "-I", src, "-c", str(count), "-W", "2", dst]
    if use_docker:
        result = docker_exec(router, *args, check=False)
    else:
        result = ssh_exec(mgmt_ip(router), shlex.join(args), check=False)
    return parse_ping(result.stdout, count)


def send_full_rtt_probe(batch_size: int = BATCH_SIZE, use_docker: bool = False) -> dict:
    name = f"RTT_{time.time()}"
    measurements = {name: {}}

    for router in IPS:
        if not router.startswith("edge"):
            continue
        for src, dst in wan_links(router):
            measurements[name][src] = ping_from(router, src, dst, batch_size, use_docker)

    return measurements


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("-n", "--count", type=int, default=BATCH_SIZE, help="pings par lien")
    p.add_argument("--docker", action="store_true", help="docker exec au lieu de ssh")
    args = p.parse_args()
    print(json.dumps(send_full_rtt_probe(args.count, args.docker), indent=2))


if __name__ == "__main__":
    main()
