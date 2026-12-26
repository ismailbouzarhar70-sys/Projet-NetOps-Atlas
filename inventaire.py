"""Niveau 1 — Inventaire du campus Atlas."""
import csv
import requests
from commun import DOSSIER, PLAN_B, DELAI, VERIFIER_TLS, param, planb, executer

CHAMPS = ("hostname", "managementIpAddress", "platformId",
          "softwareVersion", "reachabilityStatus")


def jeton():
    """Demande un jeton sans l'afficher."""
    if PLAN_B:
        return ""
    base = param("DNAC_URL").rstrip("/")
    if not base.startswith("https://"):
        raise SystemExit("DNAC_URL doit commencer par https://")
    r = requests.post(base + "/dna/system/api/v1/auth/token",
                      auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
                      timeout=DELAI, verify=VERIFIER_TLS)
    r.raise_for_status()
    donnees = r.json()
    if not isinstance(donnees, dict) or not donnees.get("Token"):
        raise SystemExit("La réponse ne contient pas de jeton.")
    return donnees["Token"]


def lire(chemin, token, fichier_planb):
    """Lit une ressource depuis le kit ou depuis Catalyst Center."""
    if PLAN_B:
        return planb(fichier_planb)
    r = requests.get(param("DNAC_URL").rstrip("/") + chemin,
                     headers={"X-Auth-Token": token},
                     timeout=DELAI, verify=VERIFIER_TLS)
    r.raise_for_status()
    return r.json()


def fichier_inventaire():
    """Identifie la réponse enregistrée par ses champs, quel que soit son nom."""
    candidats = []
    for fichier in (DOSSIER / "planb").rglob("*.json"):
        nom = fichier.relative_to(DOSSIER / "planb")
        try:
            contenu = planb(nom)
        except ValueError:
            continue
        liste = contenu.get("response") if isinstance(contenu, dict) else None
        if isinstance(liste, list) and liste and all(
            isinstance(d, dict) and "hostname" in d and "reachabilityStatus" in d
            for d in liste
        ):
            candidats.append((len(liste), str(nom)))
    if not candidats:
        raise SystemExit("Aucun inventaire reconnu dans planb. Vérifiez les fichiers JSON du kit.")
    return max(candidats)[1]


def equipements(token):
    """Renvoie la liste complète pour les niveaux 1, 2 et 5."""
    fichier = fichier_inventaire() if PLAN_B else None
    donnees = lire("/dna/intent/api/v1/network-device", token, fichier)
    liste = donnees.get("response") if isinstance(donnees, dict) else None
    if not isinstance(liste, list) or not all(isinstance(d, dict) for d in liste):
        raise SystemExit("Format inattendu : liste 'response' absente ou invalide.")
    return liste


def main():
    print("Source : plan B" if PLAN_B else "Source : Catalyst Center")
    try:
        appareils = equipements(jeton())
    except ValueError:
        raise SystemExit("Réponse JSON illisible. Vérifiez l'adresse du contrôleur.")
    tableau = [["Nom", "IP", "Modèle", "Version", "État"]]
    for appareil in appareils:
        tableau.append([str(appareil.get(c) or "-") for c in CHAMPS])

    largeurs = [max(map(len, colonne)) for colonne in zip(*tableau)]
    for ligne in tableau:
        print("  ".join(v.ljust(n) for v, n in zip(ligne, largeurs)))

    destination = DOSSIER / "inventaire.csv"
    try:
        with destination.open("w", encoding="utf-8-sig", newline="") as fichier:
            csv.writer(fichier, delimiter=";").writerows(tableau)
    except OSError as erreur:
        raise SystemExit(f"Impossible d'écrire le CSV. Fermez Excel et vérifiez les droits. {erreur}")
    print(f"{len(appareils)} équipement(s) · fichier : {destination.name}")


if __name__ == "__main__":
    executer(main)
