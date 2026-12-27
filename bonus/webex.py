"""Atlas E63 : aperçu local, liste des espaces ou envoi du rapport Markdown."""
import argparse
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[1]
API = "https://webexapis.com/v1/"


def appel(methode, ressource, **options):
    token = os.getenv("WEBEX_TOKEN", "").strip()
    if not token:
        raise SystemExit("WEBEX_TOKEN manque dans le fichier .env local.")
    try:
        reponse = requests.request(methode, API + ressource, timeout=(8, 30),
                                    headers={"Authorization": "Bearer " + token},
                                    allow_redirects=False, **options)
        if not 200 <= reponse.status_code < 300:
            raise SystemExit(f"Webex HTTP {reponse.status_code}. Vérifier le jeton, les droits et l’espace.")
        return reponse.json()
    except (requests.RequestException, ValueError):
        raise SystemExit("Réponse Webex indisponible. Vérifier l’espace avant de réessayer.")


def envoyer(rapport, espace):
    if not espace:
        raise SystemExit("Ajouter WEBEX_ROOM_ID dans .env.")
    if not rapport.strip():
        raise SystemExit("Rapport vide.")
    # Une pièce jointe conserve le rapport intégral même s’il dépasse la limite des messages.
    resultat = appel("POST", "messages",
                     data={"roomId": espace, "text": "Atlas E63 — Rapport de santé du campus"},
                     files={"files": ("rapport_sante.md", rapport.encode("utf-8"), "text/markdown")})
    if not resultat.get("id"):
        raise SystemExit("Envoi non confirmé. Vérifier Webex avant toute nouvelle tentative.")
    print("Envoi confirmé par Webex.")


def main():
    load_dotenv(RACINE / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    choix = parser.add_mutually_exclusive_group()
    choix.add_argument("--espaces", action="store_true", help="Afficher jusqu’à 100 espaces accessibles")
    choix.add_argument("--envoyer", action="store_true", help="Envoyer le fichier à WEBEX_ROOM_ID")
    args = parser.parse_args()
    if args.espaces:
        for r in appel("GET", "rooms", params={"max": 100})["items"]:
            print(r["title"], " | ", r["id"])
        return
    try:
        rapport = (RACINE / "rapport_sante.md").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        raise SystemExit("Lancer python atlas.py sante à la racine pour générer le rapport.")
    if args.envoyer:
        envoyer(rapport, os.getenv("WEBEX_ROOM_ID", "").strip())
    else:
        print("Aperçu local, aucun envoi.\n", rapport)


if __name__ == "__main__":
    main()
