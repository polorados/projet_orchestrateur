#!/usr/bin/env python3
"""decide.py : transforme des mesures de RTT en local-prefs BGP.

Entrée (measure.py), fichier JSON :
    {"RTT_<time>": {"<ip source>": [rtt1, rtt2, ...], ...}}
    Le routeur de chaque IP source est retrouvé dans intent.json.

Sortie (configure.py) :
    {"edge-a": [{"neighbor": "10.0.1.1", "local_pref": 200},
            {"neighbor": "10.0.2.1", "local_pref": 100}],
    "edge-b": [...]}
    Un routeur dont tous les liens sont en échec est absent : on ne change rien.

Usage :
    python3 decide.py rtt.json            # résultat sur stdout
    python3 measure.py | python3 decide.py -o decisions.json
"""
import argparse
import json
import sys
from pathlib import Path

PREF_BEST = 200
PREF_OTHER = 100

# On ne quitte le lien actuel que si le nouveau est nettement meilleur (les deux à la fois)
MIN_GAIN_MS = 1.0
MIN_GAIN_RATIO = 0.20

INTENT = Path(__file__).resolve().parent / "intent.json"


def load_neighbors(path=INTENT) -> dict:
    """IP source (côté edge) -> (routeur, IP du voisin BGP en face).

    Ex : "10.0.1.2" -> ("edge-a", "10.0.1.1")
    Les loopbacks et les liens vers le controller sont exclus : pas de voisin BGP.
    """
    intent = json.loads(Path(path).read_text())
    asn, ips = intent["AS"], intent["IP"]
    neighbors = {}
    for router, addrs in ips.items():
        for cidr, peer in addrs.items():
            if "controller" in (router, peer) or peer not in asn:
                continue
            src = cidr.split("/")[0]
            # IP du voisin : l'adresse du routeur 'peer' tournée vers 'router'
            peer_ip = next((c.split("/")[0] for c, r in ips.get(peer, {}).items()
                            if r == router), None)
            neighbors[src] = (router, peer_ip)
    return neighbors


NEIGHBORS = load_neighbors()


def latest(measures: dict) -> dict:
    """Retourne le bloc {ip: [rtt...]} de la mesure la plus récente."""
    if not measures:
        return {}
    # Comparaison numérique : en texte, "RTT_9.5" serait après "RTT_10.5"
    return measures[max(measures, key=lambda k: float(k.removeprefix("RTT_")))]


def mean_rtt(rtts: list) -> float:
    ok = [r for r in rtts if r is not None]
    return sum(ok) / len(ok) if ok else float("inf")


def choose(links: list, current: str | None) -> str:
    """Voisin à préférer parmi links = [(rtt moyen, voisin), ...].

    Garde 'current' sauf si le meilleur lien gagne au moins MIN_GAIN_MS et MIN_GAIN_RATIO.
    """
    best_rtt, best_ip = min(links)
    current_rtt = next((rtt for rtt, ip in links if ip == current), None)
    if current_rtt is None or current_rtt == float("inf"):
        return best_ip  # pas de choix précédent, ou lien actuel mort
    gain = current_rtt - best_rtt
    if gain >= MIN_GAIN_MS and gain >= MIN_GAIN_RATIO * current_rtt:
        return best_ip
    if current:
        return current
    else:
        return "error"


def preferred(neighbors: list) -> str:
    """Voisin préféré dans la décision d'un routeur."""
    # PREF_BEST = 200
    return next(n["neighbor"] for n in neighbors if n["local_pref"] == PREF_BEST)


def decide(measures: dict, current: dict | None = None) -> dict:
    """current : {routeur: voisin actuellement préféré}. Sans lui, pas de seuil."""
    current = current or {}
    groups = {}
    for ip, rtts in latest(measures).items():
        if ip not in NEIGHBORS:
            print(f"[{ip}] ignorée (pas un lien BGP de intent.json)", file=sys.stderr)
            continue
        router, neighbor = NEIGHBORS[ip]
        groups.setdefault(router, []).append((mean_rtt(rtts), neighbor))

    decisions = {}
    for router, links in groups.items():
        if min(links)[0] == float("inf"):
            print(f"[{router}] aucun lien ne répond : local-prefs inchangées", file=sys.stderr)
            continue
        best_ip = choose(links, current.get(router))
        decisions[router] = [
            {"neighbor": ip, "local_pref": PREF_BEST if ip == best_ip else PREF_OTHER}
            for _, ip in sorted(links, key=lambda x: x[1])
        ]
    return decisions


def main():
    if __doc__:
        p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    else:
        p = argparse.ArgumentParser()
    p.add_argument("input", nargs="?", help="fichier JSON de measure.py")
    p.add_argument("-o", "--output", help="fichier de sortie")
    args = p.parse_args()

    if args.input:
        with open(args.input) as f:
            measures = json.load(f)
    else:
        measures = json.load(sys.stdin)

    out = json.dumps(decide(measures), indent=2)
    if args.output:
        with open(args.output, "w") as f:
            f.write(out + "\n")
    else:
        print(out)


if __name__ == "__main__":
    main()
