"""Niveau 2 — Rapport du campus Atlas."""
import argparse
from datetime import datetime
from commun import DOSSIER, PLAN_B, executer
from inventaire import jeton, lire, equipements

SEUIL = 80


def ressource(nom, token):
    fichier = nom + ".json"
    if PLAN_B:
        # Accepte par exemple dnac_network_health.json et network-health.json.
        cle = nom.replace("-", "")
        choix = [p for p in (DOSSIER / "planb").rglob("*.json")
                 if cle in p.stem.lower().replace("_", "").replace("-", "")]
        if len(choix) != 1:
            raise SystemExit(f"Vérifiez le nom du fichier plan B pour {nom}.")
        fichier = choix[0].relative_to(DOSSIER / "planb")
    data = lire("/dna/intent/api/v1/" + nom, token, fichier)
    lignes = data.get("response") if isinstance(data, dict) else None
    if not isinstance(lignes, list) or not all(isinstance(x, dict) for x in lignes):
        raise SystemExit(f"Réponse inattendue pour {nom}.")
    return lignes


def incidents_ouverts(lignes):
    resultat = []
    for incident in lignes:
        etat = str(incident.get("status") or incident.get("issueStatus") or "").upper()
        if etat and etat not in ("ACTIVE", "OPEN", "IN_PROGRESS", "IN PROGRESS", "NEW"):
            continue
        priorite = str(incident.get("priority") or "?").upper()
        if priorite in ("1", "2", "3", "4"):
            priorite = "P" + priorite
        titre = incident.get("name") or incident.get("issueName") or incident.get("issueId") or "Sans titre"
        resultat.append((priorite, str(titre)))
    return sorted(resultat, key=lambda x: x[0] if x[0] != "?" else "Z")


def rapport(appareils, reseau, clients, incidents, seuil, source):
    score = reseau.get("healthScore")
    if score is None:
        raise SystemExit("Score réseau absent de la réponse.")
    alertes = []
    if float(score) < seuil:
        alertes.append(f"Santé du réseau à {score}/100, sous le seuil de {seuil}.")
    for d in appareils:
        if str(d.get("reachabilityStatus")).lower() == "unreachable":
            alertes.append(f"Équipement injoignable : {d.get('hostname', '?')}")
    ouverts = incidents_ouverts(incidents)
    for p, titre in ouverts:
        if p in ("P1", "P2"):
            alertes.append(f"Incident {p} : {titre}")

    texte = [f"# État du campus Atlas · {datetime.now():%d/%m/%Y %H:%M}",
             "", f"Source : {source} · Seuil : {seuil}/100", "", "## Alertes", ""]
    texte.extend("- " + a for a in alertes or ["Aucune alerte."])
    total = reseau.get("totalCount", len(appareils))
    bons = reseau.get("goodCount")
    mauvais = reseau.get("badCount")
    inconnus = reseau.get("noHealthCount")
    if mauvais is None and bons is not None and inconnus is not None:
        mauvais = int(total) - int(bons) - int(inconnus)
    texte += ["", "## Équipements", "", f"**Score réseau : {score}/100**", "",
              f"- Total : {total}", f"- En bonne santé : {bons if bons is not None else 'ND'}",
              f"- En mauvaise santé : {mauvais if mauvais is not None else 'ND'}",
              f"- Sans mesure : {inconnus if inconnus is not None else 'ND'}", ""]
    for d in appareils:
        texte.append(f"- {d.get('hostname', '?')} · {d.get('managementIpAddress', '?')} · {d.get('reachabilityStatus', '?')}")

    texte += ["", "## Clients", ""]
    global_client = next((c for c in clients if c.get("siteId") == "global"),
                         clients[0] if clients else {})
    details = {d["scoreCategory"]["value"]: d for d in global_client.get("scoreDetail", [])
               if isinstance(d.get("scoreCategory"), dict) and "value" in d["scoreCategory"]}
    for code, nom in [("WIRED", "Filaires"), ("WIRELESS", "Wi-Fi")]:
        d = details.get(code, {})
        valeur = d.get("scoreValue")
        if str(valeur) == "-1":
            bilan = "0 (aucun client)"
        else:
            note = "indisponible" if valeur is None else f"{valeur}/100"
            bilan = f"{d.get('clientCount', 'ND')} · score {note}"
        texte.append(f"- {nom} : {bilan}")
    texte += ["", "## Incidents ouverts", ""]
    texte.extend([f"- **{p}** · {titre}" for p, titre in ouverts] or ["Aucun incident ouvert."])
    return "\n".join(texte) + "\n"


def main(seuil=SEUIL, simulation=False):
    if simulation:
        # Jeu de test indépendant du réseau et du kit de secours.
        source = "Simulation pédagogique (données fictives)"
        appareils = [dict(hostname="test-01", managementIpAddress="192.0.2.1",
                          reachabilityStatus="Reachable")]
        reseau = dict(healthScore=95, totalCount=1, goodCount=1, noHealthCount=0)
        clients = [{"scoreDetail": [dict(scoreCategory={"value": c}, clientCount=0,
                                         scoreValue=-1) for c in ("WIRED", "WIRELESS")]}]
        incidents = []
    else:
        source = "Plan B" if PLAN_B else "Catalyst Center"
        token = jeton()
        appareils = equipements(token)
        reseaux = ressource("network-health", token)
        if not reseaux:
            raise SystemExit("Aucune mesure de santé réseau reçue.")
        reseau = reseaux[0]
        clients = ressource("client-health", token)
        incidents = ressource("issues", token)
    contenu = rapport(appareils, reseau, clients, incidents, seuil, source)
    nom = "rapport_sante" + ("_simulation" if simulation else "")
    if seuil != SEUIL:
        nom += f"_seuil{seuil}"
    chemin = DOSSIER / (nom + ".md")
    chemin.write_text(contenu, encoding="utf-8")
    print(contenu)
    print("Rapport enregistré :", chemin.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seuil", type=int, default=SEUIL)
    parser.add_argument("--simulation", action="store_true", help="Score fictif de 95, hors ligne")
    args = parser.parse_args()
    if not 0 <= args.seuil <= 100:
        parser.error("Le seuil doit être compris entre 0 et 100.")
    executer(main, args.seuil, args.simulation)
