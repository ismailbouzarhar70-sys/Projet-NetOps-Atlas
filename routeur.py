"""Atlas · Niveau 3. PLAN_B=1 isole toutes les opérations du réseau."""
import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

import requests
from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

BASE = "ietf-interfaces:interfaces"
MASQUE = "255.255.255.255"
FORMAT = "application/yang-data+json"


def nom_loopback():
    if not re.fullmatch(r"E[0-9]{2}", ETUDIANT) or numero_etudiant() == 0:
        raise SystemExit("Vérifiez ETUDIANT dans .env (exemple : E63).")
    return f"Loopback{100 + numero_etudiant()}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def modele():
    return {"name": nom_loopback(), "description": f"Projet Atlas - etudiant {ETUDIANT}",
            "type": "iana-if-type:softwareLoopback", "enabled": True,
            "ietf-ip:ipv4": {"address": [{"ip": adresse_loopback(), "netmask": MASQUE}]}}


def etat_local():
    # État simulé entre deux commandes, hors du dépôt et des fichiers du kit.
    return Path.home() / ".atlas-planb" / (nom_loopback() + ".json")


def requete(methode, chemin, corps=None):
    if PLAN_B:
        raise SystemExit("Accès réseau interdit en plan B.")
    url = "https://{}:{}/restconf/data/{}".format(
        param("XE_HOST"), param("XE_RESTCONF_PORT", "443"), chemin)
    r = requests.request(methode, url, json=corps, timeout=DELAI, verify=VERIFIER_TLS,
                         auth=(param("XE_USER"), param("XE_PASSWORD")),
                         headers={"Accept": FORMAT, "Content-Type": FORMAT},
                         allow_redirects=False)
    r.raise_for_status()
    if not 200 <= r.status_code < 300:
        raise SystemExit(f"Réponse inattendue : HTTP {r.status_code}")
    return r


def interfaces():
    data = (planb("restconf_interfaces.json") if PLAN_B
            else requete("GET", BASE).json())
    if isinstance(data, dict):
        data = data.get(BASE, data.get("interfaces", data))
    if isinstance(data, dict):
        data = data.get("interface", data.get("ietf-interfaces:interface"))
    if not isinstance(data, list) or not all(isinstance(i, dict) and i.get("name") for i in data):
        raise SystemExit("Structure des interfaces inattendue. Vérifiez le JSON.")
    if PLAN_B:
        # La copie locale seule représente la Loopback personnelle.
        data = [i for i in data if i["name"] != nom_loopback()]
        if etat_local().exists():
            data.append(json.loads(etat_local().read_text(encoding="utf-8")))
    return data


def adresses(i):
    ipv4 = i.get("ietf-ip:ipv4") or i.get("ipv4") or {}
    return ipv4.get("address") or []


def lire():
    h = (planb("restconf_hostname.json") if PLAN_B else
         requete("GET", "Cisco-IOS-XE-native:native/hostname").json())
    if isinstance(h, dict):
        h = h.get("Cisco-IOS-XE-native:hostname", h.get("hostname"))
    if not h:
        raise SystemExit("Nom du routeur absent de la réponse.")
    print("Routeur :", h)
    print(f"{'Interface':22} {'Adresse / masque':33} {'Active':8} Description")
    for i in interfaces():
        ips = ", ".join("{}/{}".format(a.get("ip"), a.get("netmask", a.get("prefix-length", "?")))
                        for a in adresses(i))
        print(f"{i['name']:22} {ips or '-':33} {str(i.get('enabled', 'ND')):8} {i.get('description', '')}")


def trouver():
    return next((i for i in interfaces() if i["name"] == nom_loopback()), None)


def conforme(i):
    return (i and i.get("description") == modele()["description"]
            and i.get("type", "").split(":")[-1] == "softwareLoopback"
            and len(adresses(i)) == 1 and adresses(i)[0].get("ip") == adresse_loopback()
            and (adresses(i)[0].get("netmask") == MASQUE
                 or str(adresses(i)[0].get("prefix-length")) == "32"))


def verifier():
    i = trouver()
    if not i:
        raise SystemExit(nom_loopback() + " absente.")
    if not conforme(i) or i.get("enabled", True) is not True:
        raise SystemExit("Configuration différente de celle attendue. Aucune correction automatique.")
    print("Vérification OK :", i["name"], adresse_loopback() + "/" + MASQUE, i["description"])


def modifier(action):
    cible = nom_loopback()
    if not PLAN_B and ETUDIANT != "E63":
        raise SystemExit("Écriture réelle limitée à E63 pour cette version du projet.")
    avant = trouver()
    if avant and not conforme(avant):
        raise SystemExit("Interface existante différente du modèle personnel. Modification annulée.")
    creation = action == "creer"
    if not creation and not avant:
        print(cible, "déjà absente.")
        return
    if PLAN_B:
        fichier = etat_local()
        if creation:
            fichier.parent.mkdir(exist_ok=True)
            fichier.write_text(json.dumps(modele()), encoding="utf-8")
            print(cible, "PUT simulé :", "déjà présente" if avant else "créée")
        else:
            fichier.unlink(missing_ok=True)
            print(cible, "DELETE simulé.")
    else:
        chemin = BASE + "/interface=" + cible
        methode = "PUT" if creation else "DELETE"
        corps = {"ietf-interfaces:interface": modele()} if creation else None
        r = requete(methode, chemin, corps)
        print(cible, methode, "HTTP", r.status_code)
    if creation:
        verifier()
    elif trouver() is not None:
        raise SystemExit("Suppression non confirmée.")
    else:
        print("Absence confirmée :", cible)


def creer():
    modifier("creer")


def supprimer():
    modifier("supprimer")


def netconf():
    if PLAN_B:
        xml = planb("netconf_loopback.xml")
        print("XML enregistré par le formateur, indépendant de la simulation locale.")
    else:
        from ncclient import manager
        from ncclient.errors import NCClientError
        filtre = ('<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">'
                  f'<interface><name>{nom_loopback()}</name></interface></interfaces>')
        try:
            with manager.connect(host=param("XE_HOST"), port=int(param("XE_NETCONF_PORT", "830")),
                                 username=param("XE_USER"), password=param("XE_PASSWORD"),
                                 hostkey_verify=True, allow_agent=False, look_for_keys=False,
                                 timeout=DELAI, device_params={"name": "iosxe"}) as session:
                xml = session.get_config(source="running", filter=("subtree", filtre)).data_xml
        except NCClientError as erreur:
            raise SystemExit(f"NETCONF indisponible ({type(erreur).__name__}). Vérifiez la clé SSH et le port.")
    racine = ET.fromstring(xml)
    ET.indent(racine)
    print(ET.tostring(racine, encoding="unicode"))
    valeurs = {n.text.strip() for n in racine.iter() if n.text}
    if not {nom_loopback(), adresse_loopback()} <= valeurs:
        print("Le XML ne confirme pas le couple", nom_loopback(), adresse_loopback())


def main():
    actions = dict(lire=lire, creer=creer, verifier=verifier, netconf=netconf, supprimer=supprimer)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=actions,
                        help="Sans action : lire, créer, vérifier puis lire en NETCONF.")
    action = parser.parse_args().action
    print("PLAN B — simulation locale" if PLAN_B else "Mode connecté — routeur réel")
    for cle in ([action] if action else ["lire", "creer", "verifier", "netconf"]):
        actions[cle]()


if __name__ == "__main__":
    try:
        executer(main)
    except (ValueError, OSError, ET.ParseError) as erreur:
        raise SystemExit(f"Lecture impossible : {erreur}")
