# Orchestrator Project
Welcome to our SDWAN orchestrator project

To create the topology do :
```bash
mkdir ../sdwlab
cp lab_test.py ../sdwlab
cp config.py ../sdwlab
cd ../sdwlab
python lab_test.py
containerlab deploy
```

We thought of doing something like this 

```mermaid
stateDiagram-v2
probe1 --> `measure.py`
probe2 --> `measure.py`
probe3 --> `measure.py`
... --> `measure.py`
`measure.py` --> `decide.py` : json format 1
`decide.py` --> `configure.py` : json format 2
`configure.py` --> router1
`configure.py` --> router2
`configure.py` --> router3
`configure.py` --> ....
```

## Scenari
We imagine different scenari : 
#### Scenario 1
 - `measure.py` asks for isp1 and isp2 to measure latency and sends it to `decide.py`.
 - `decide.py` chooses what BGP attributes to change and sends his decisions to `configure.py`
 - `configure.py` sends the updates to the isp's
FOLLOW-UP : implement this mechanism for all links and for different metrics

#### Scenario 2
 - `measure.py` asks for isp1 and isp2 to measure some data **over time** and sends it to `decide.py`
 - `decide.py` sets the BGP attributes **anticipating** a degradation of QoS.
 - `configure.py` sends the udpates to the isp's
FOLLOw-UP : implement this for different time scale (annual, monthly, daily, reactivly, ...)

#### Scenario 3
 - `measure.py` finds the fastest links
 - based on a QoS preference `decide.py`, choose a link over another one.
 - `configure.py` sends the updates to the isp's

Format des données : 
 measure → decide: measurements
{
  "RTT_1797169315.36": {
    "10.0.1.2": [0.110, 0.059, 0.069],
    "10.0.2.2": [0.150, null, 0.061],
    "10.0.3.2": [0.095, 0.070, 0.126]
  }
}

decide → configure: decisions
{
  "edge-a": [
    {"neighbor": "10.0.1.1", "local_pref": 100},
    {"neighbor": "10.0.2.1", "local_pref": 200}
  ],
  "edge-b": [ ... ]
}


## TODO
utiliser les nftables pour inspécter les ports et savoir quels ports sont utilisés pour donner des priorités en fonction. 

ex : 
port:1 pour les alertes

port:90 pour les appels urgent
port:80 pour les streaming urgents
port:70 pour les services de l’entreprise

port:900 pour les appels fun
port:800 pour les streamings funs
port:700 pour les services non essentiels


ISSUES : 
 - il faut fix le host pour qu’il puisse ping correctement et qu’il ait les tools pour curl, etc...
 - il faut ajouter le packet pour le filtrage qui s’appelle `nft` sur les images frrouting en utilisant `apk install nft` automatiser ceci
 - il est possible de mettre des regles de routages pour dropper en fonction des ports !
