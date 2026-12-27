"""Lancement Ansible sous Linux/WSL avec les valeurs du .env local."""
import argparse
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit
from dotenv import load_dotenv

ici = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("action", nargs="?", default="apercu",
                    choices=["apercu", "lister", "verifier", "deployer", "supprimer"])
args = parser.parse_args()
env = os.environ.copy()
if args.action != "apercu":
    load_dotenv(ici.parent / ".env")
    url = urlsplit(os.getenv("APIC_URL", ""))
    if (url.scheme != "https" or url.username or url.hostname != "sandboxapicdc.cisco.com"
            or url.port not in (None, 443) or os.getenv("ETUDIANT") != "E63"
            or os.getenv("PLAN_B") != "0"):
        raise SystemExit("Requis : E63, PLAN_B=0 et URL HTTPS de la sandbox sandboxapicdc.cisco.com.")
    env.update(ACI_HOST=url.hostname, ACI_USERNAME=os.getenv("APIC_USER", ""),
               ACI_PASSWORD=os.getenv("APIC_PASSWORD", ""))
    if not env["ACI_USERNAME"] or not env["ACI_PASSWORD"]:
        raise SystemExit("Compléter APIC_USER et APIC_PASSWORD dans .env.")
    if args.action == "supprimer" and input("Pour supprimer ce tenant, taper Atlas-E63 : ") != "Atlas-E63":
        raise SystemExit("Suppression annulée.")
raise SystemExit(subprocess.call(["ansible-playbook", "-i", "localhost,", str(ici / "datacenter.yml"),
                                  "-e", "action_atlas=" + args.action], env=env))
