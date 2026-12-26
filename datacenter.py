"""Niveau 4 — APIC du projet Atlas E63. Sans argument : liste, déploie et vérifie."""
import argparse
import requests
from commun import DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, param

TENANT = "Atlas-E63"
DESCRIPTION = "Projet NetOps, etudiant E63"
CHEMIN = "/api/mo/uni/tn-" + TENANT + ".json"


def objet(classe, *enfants, **attributs):
    contenu = {"attributes": attributs}
    if enfants:
        contenu["children"] = list(enfants)
    return {classe: contenu}


def modele_tenant():
    vrf = objet("fvCtx", name="vrf-prod")
    bd = objet("fvBD", objet("fvRsCtx", tnFvCtxName="vrf-prod"),
               objet("fvSubnet", ip="10.163.1.1/24"), name="bd-boutique")
    entree = objet("vzEntry", name="tcp-5432", etherT="ip", prot="tcp",
                   dFromPort="5432", dToPort="5432")
    filtre = objet("vzFilter", entree, name="postgresql")
    lien = objet("vzRsSubjFiltAtt", tnVzFilterName="postgresql")
    contrat = objet("vzBrCP", objet("vzSubj", lien, name="sql"), name="web-vers-db")

    def epg(nom, role):
        return objet("fvAEPg", objet("fvRsBd", tnFvBDName="bd-boutique"),
                     objet(role, tnVzBrCPName="web-vers-db"), name=nom)

    app = objet("fvAp", epg("web", "fvRsCons"), epg("db", "fvRsProv"), name="boutique")
    return objet("fvTenant", vrf, bd, filtre, contrat, app, name=TENANT, descr=DESCRIPTION)


def api(s, methode, chemin, corps=None):
    url = param("APIC_URL").rstrip("/")
    if PLAN_B or ETUDIANT != "E63" or not url.startswith("https://"):
        raise SystemExit("Ce script connecté exige PLAN_B=0, ETUDIANT=E63 et une URL APIC HTTPS.")
    r = s.request(methode, url + chemin, json=corps, verify=VERIFIER_TLS,
                  timeout=DELAI, allow_redirects=False)
    if r.status_code in (401, 403):
        raise SystemExit(f"HTTP {r.status_code} : vérifiez les identifiants ou la session APIC.")
    if not 200 <= r.status_code < 300:
        raise SystemExit(f"{methode} {chemin} : HTTP {r.status_code}")
    data = r.json().get("imdata") if r.content else None
    if not isinstance(data, list) or any("error" in item for item in data):
        raise SystemExit("Réponse APIC invalide ou erreur signalée par le contrôleur.")
    return data


def connexion():
    s = requests.Session()
    login = objet("aaaUser", name=param("APIC_USER"), pwd=param("APIC_PASSWORD"))
    api(s, "POST", "/api/aaaLogin.json", login)
    if "APIC-cookie" not in s.cookies:
        raise SystemExit("Cookie APIC absent après la connexion.")
    return s


def lister_tenants(s):
    return sorted(t["fvTenant"]["attributes"]["name"]
                  for t in api(s, "GET", "/api/class/fvTenant.json"))


def lire(s):
    lignes = api(s, "GET", CHEMIN + "?rsp-subtree=full")
    if not lignes:
        return None
    a = lignes[0]["fvTenant"]["attributes"]
    if len(lignes) != 1 or a.get("name") != TENANT or a.get("descr") != DESCRIPTION:
        raise SystemExit("Nom ou description inattendus. Arrêt pour protéger les autres tenants.")
    return lignes[0]


def comparer(attendu, reel, parent="", afficher=True):
    """Vérifie aussi les relations sous leur parent, notamment les rôles web et db."""
    classe, spec = next(iter(attendu.items()))
    valeurs = spec["attributes"]
    chemin = parent + "/" + classe + "=" + next(iter(valeurs.values()))
    trouve = reel[classe]
    if afficher:
        print(chemin)
    for enfant in spec.get("children", []):
        cle, modele = next(iter(enfant.items()))
        attrs = modele["attributes"]
        candidats = [e for e in trouve.get("children", []) if cle in e
                      and all(str(e[cle]["attributes"].get(k)) == v for k, v in attrs.items())]
        if len(candidats) != 1:
            raise SystemExit(f"Objet absent ou différent dans {chemin} : {cle} {attrs}")
        comparer(enfant, candidats[0], chemin, afficher)


def verifier(s):
    contenu = lire(s)
    if contenu is None:
        print(TENANT, "absent.")
        return False
    comparer(modele_tenant(), contenu)
    print(TENANT, "OK : objets et relations attendus retrouvés.")
    return True


def deployer(s):
    avant = lire(s)
    if avant:
        comparer(modele_tenant(), avant, afficher=False)
    api(s, "POST", "/api/mo/uni.json", modele_tenant())
    if not verifier(s):
        raise SystemExit("Déploiement non confirmé.")
    print(TENANT, "déjà présent, modèle réappliqué." if avant else "créé.")


def supprimer(s):
    avant = lire(s)
    if not avant:
        print(TENANT, "déjà absent.")
        return
    comparer(modele_tenant(), avant, afficher=False)
    api(s, "DELETE", CHEMIN)
    if lire(s) is not None:
        raise SystemExit("Suppression non confirmée.")
    print(TENANT, "suppression confirmée.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=["lister", "deployer", "verifier", "supprimer"])
    choix = parser.parse_args().action
    with connexion() as s:
        if choix in (None, "lister"):
            noms = lister_tenants(s)
            print(len(noms), "tenants :", ", ".join(noms))
        if choix in (None, "deployer"):
            deployer(s)  # Inclut la vérification.
        elif choix == "verifier":
            verifier(s)
        elif choix == "supprimer":
            supprimer(s)


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.SSLError:
        raise SystemExit("Certificat TLS non vérifié. Vérifiez l'URL et le certificat APIC.")
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as e:
        raise SystemExit(f"Connexion ou réponse APIC à vérifier ({type(e).__name__}).")
