"""Compare l'arbre transmis par Ansible avec le modèle du niveau 4."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import datacenter as aci

if __name__ == "__main__":
    reel = json.load(sys.stdin)
    a = reel["fvTenant"]["attributes"]
    if a.get("name") != "Atlas-E63" or a.get("descr") != aci.DESCRIPTION:
        raise SystemExit("Le tenant ne correspond pas au projet E63.")
    aci.comparer(aci.modele_tenant(), reel)
