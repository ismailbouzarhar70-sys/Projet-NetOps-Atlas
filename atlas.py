"""Orchestration du projet NetOps Atlas E63."""
import argparse
import json
import os
from pathlib import Path
import requests
import commun
import inventaire
import sante
import routeur
import datacenter as aci

ETAT_ACI = Path.home() / ".atlas-planb" / "tenant-E63.json"


def tenant_local():
    if not ETAT_ACI.exists():
        return None
    return json.loads(ETAT_ACI.read_text(encoding="utf-8"))


def tenant(s):
    return tenant_local() if commun.PLAN_B else aci.lire(s)


def piloter(action, s):
    nom = routeur.nom_loopback()
    if action == "nettoyer":
        routeur.supprimer()
        if commun.PLAN_B:
            present = ETAT_ACI.exists()
            ETAT_ACI.unlink(missing_ok=True)
            print(aci.TENANT, "supprimé localement." if present else "déjà absent.")
        else:
            aci.supprimer(s)
        return

    interface = routeur.trouver()
    contenu = tenant(s)
    if action == "etat":
        print(nom, "présente" if interface else "absente")
        print(aci.TENANT, "présent" if contenu else "absent")
        return

    # Contrôler les deux cibles avant de modifier quoi que ce soit.
    if contenu:
        aci.comparer(aci.modele_tenant(), contenu, afficher=False)
    if interface and not routeur.conforme(interface):
        raise SystemExit("Loopback différente du modèle E63. Arrêt.")
    print("1/3 Routeur")
    if interface and interface.get("enabled", True) is True:
        print(nom, "déjà là.")
    else:
        routeur.creer()
    print("2/3 Datacenter")
    if contenu:
        print(aci.TENANT, "déjà là.")
    elif commun.PLAN_B:
        ETAT_ACI.parent.mkdir(exist_ok=True)
        ETAT_ACI.write_text(json.dumps(aci.modele_tenant()), encoding="utf-8")
        print(aci.TENANT, "créé localement.")
    else:
        aci.deployer(s)
    print("3/3 Vérification")
    routeur.verifier()
    apres = tenant(s)
    if not apres:
        raise SystemExit("Tenant absent après déploiement.")
    aci.comparer(aci.modele_tenant(), apres, afficher=False)
    print(aci.TENANT, "conforme. Objets et relations vérifiés.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commandes = parser.add_subparsers(dest="action", required=True)
    for nom, aide in [
        ("inventaire", "Afficher les équipements et exporter inventaire.csv."),
        ("sante", "Générer rapport_sante.md."),
        ("etat", "Consulter la présence de Loopback163 et Atlas-E63."),
        ("deployer", "Créer les objets E63 manquants et vérifier les deux cibles."),
        ("nettoyer", "Supprimer Loopback163 et le tenant Atlas-E63 avec ses objets.")]:
        commandes.add_parser(nom, help=aide, description=aide)
    action = parser.parse_args().action
    if action == "inventaire":
        return inventaire.main()
    if action == "sante":
        return sante.main()
    if commun.ETUDIANT != "E63":
        raise SystemExit("Cette version est réservée à ETUDIANT=E63.")
    mode = os.getenv("PLAN_B_ROUTEUR", "1")
    if mode not in ("0", "1"):
        raise SystemExit("PLAN_B_ROUTEUR doit valoir 0 ou 1.")
    routeur.PLAN_B = commun.PLAN_B or mode == "1"
    print("Routeur :", "simulation locale" if routeur.PLAN_B else "réel")
    print("ACI :", "simulation locale" if commun.PLAN_B else "APIC réel")
    if commun.PLAN_B:
        piloter(action, None)
    else:
        with aci.connexion() as session:
            piloter(action, session)


if __name__ == "__main__":
    try:
        main()
    except requests.HTTPError as erreur:
        raise SystemExit(f"HTTP {erreur.response.status_code}. Vérifiez les accès de la sandbox.")
    except (requests.RequestException, OSError, ValueError, KeyError, TypeError) as erreur:
        raise SystemExit(f"Opération interrompue ({type(erreur).__name__}). Vérifiez la connexion, les fichiers et atlas.py etat.")
