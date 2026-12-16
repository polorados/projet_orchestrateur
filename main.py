"""main.py : boucle measure -> decide -> configure, à lancer dans le conteneur controller."""
import time

from configure import configure
from constants import BATCH_SIZE, TIME_BETWEEN_PROBE
from decide import decide, preferred
from measure import send_full_rtt_probe


def step(current: dict) -> None:
    """Un tour de boucle. current : {routeur: voisin préféré déjà appliqué}, mis à jour."""
    """
    {
        "edge-a": [
            {"neighbor": "10.0.1.1", "local_pref": 100},
            {"neighbor": "10.0.2.1", "local_pref": 200}
        ],
        "edge-b": [ ... ]
    }
    """
    rtt = send_full_rtt_probe(BATCH_SIZE)
    decisions = decide(rtt, current)

    # Ne configure que ce qui change : chaque passage relance un soft reset BGP
    changes = {r: n for r, n in decisions.items() if preferred(n) != current.get(r)}

    updates = configure(changes)

    for router in updates:
        new = preferred(changes[router])
        print(f"[{router}] lien préféré : {current.get(router)} -> {new}", flush=True)
        current[router] = new  # seulement si appliqué, sinon on réessaie au tour suivant


if __name__ == "__main__":
    current = {}
    while True:
        step(current)
        # 5 seconds
        time.sleep(TIME_BETWEEN_PROBE)
