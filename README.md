# Atlas Distribution — NetOps Cisco · E63

Projet individuel de virtualisation des réseaux · GSR2 · ENSA de Tanger

`atlas.py` réunit l’inventaire et la supervision du campus, la gestion de Loopback163 sur IOS XE et le déploiement du tenant Atlas-E63 sur Cisco ACI. Les réponses aux questions figurent dans [REPONSES.md](REPONSES.md) et les preuves dans [captures](captures/).

## Installation sous Windows

Prérequis : Python 3.10 ou plus, Git et le kit étudiant contenant `commun.py` et `planb/`. Postman permet de reproduire les requêtes du dossier `postman/`. Depuis la racine du dépôt, dans PowerShell, préparer le poste une seule fois.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.exemple .env }
git check-ignore .env
```

La dernière commande doit afficher `.env`. Pour chaque nouveau terminal, activer l’environnement avec `.\venv\Scripts\Activate.ps1`. Si PowerShell bloque le script, remplacer `python` par `.\venv\Scripts\python.exe` dans les commandes suivantes.

## Configuration locale

Renseigner les valeurs de la réservation DevNet dans `.env`. Conserver les mots de passe, jetons et cookies hors du dépôt et des captures.

| Paramètres | Utilisation |
|---|---|
| `ETUDIANT=E63` | Version destinée au tenant Atlas-E63 et à Loopback163, adresse 10.100.63.1/32 |
| `DNAC_URL`, `DNAC_USER`, `DNAC_PASSWORD` | URL HTTPS de Catalyst Center et identifiants du campus |
| `APIC_URL`, `APIC_USER`, `APIC_PASSWORD` | URL HTTPS et identifiants ACI |
| `XE_HOST`, `XE_USER`, `XE_PASSWORD` | Nom DNS sans protocole et identifiants IOS XE |
| `XE_RESTCONF_PORT=443`, `XE_NETCONF_PORT=830` | Ports annoncés par la sandbox |
| `VERIFIER_TLS=1` | Vérifier le certificat HTTPS avec une chaîne de confiance valide. La valeur 0 désactive ce contrôle et expose les identifiants à une interception. |

Le compte DevNet utilisé autorise une seule réservation à la fois. Les commandes du campus et celles du datacenter peuvent donc être testées en deux séances.

| PLAN_B | PLAN_B_ROUTEUR | Comportement de `atlas.py` |
|---|---|---|
| 0 | 1 | Mode testé. Campus et APIC en ligne selon la commande, routeur simulé. |
| 0 | 0 | Accès réels aux équipements. Réservé aux sessions où les services nécessaires sont accessibles. |
| 1 | 1 | Mode local. Campus et routeur utilisent le kit. Le tenant est simulé à partir du modèle Python. |

`PLAN_B_ROUTEUR` vaut 1 par défaut et s’applique uniquement à `atlas.py`. Pour utiliser directement `routeur.py` hors ligne, régler `PLAN_B=1`. Le script autonome `datacenter.py` exige `PLAN_B=0`. Les états simulés persistent dans `.atlas-planb` sous le profil utilisateur. Nettoyer dans le même mode que le déploiement.

## Commandes

| Commande | Résultat |
|---|---|
| `python atlas.py -h` | Aide des cinq commandes |
| `python atlas.py inventaire` | Tableau des équipements et export `inventaire.csv` séparé par des points-virgules |
| `python atlas.py sante` | Rapport `rapport_sante.md` avec alertes, équipements, clients et incidents ouverts |
| `python atlas.py etat` | Présence de la Loopback et du tenant dans les modes affichés |
| `python atlas.py deployer` | Création des ressources manquantes puis vérification des deux configurations |
| `python atlas.py nettoyer` | Suppression de la Loopback personnelle et du tenant Atlas-E63 avec ses enfants |

### Campus

Avec Catalyst Center actif, lancer `inventaire` puis `sante`. Quatre commutateurs, sw1 à sw4, étaient joignables. Le rapport indiquait zéro client filaire, zéro client Wi-Fi et aucun incident ouvert. Les alertes concernent un score inférieur à 80, un équipement injoignable ou un incident actif P1/P2. Un score client de -1 signifie qu’il n’y a aucun client. Le test `python sante.py --seuil 100 --simulation` emploie un score fictif de 95 pour démontrer l’alerte.

### Déploiement et nettoyage

Avec ACI actif et le routeur en plan B, vérifier la cible E63 avant toute écriture. Le modèle associe les EPG web et db de l’application boutique au domaine bd-boutique dans vrf-prod. Le contrat web-vers-db autorise TCP 5432 vers db. La passerelle est 10.163.1.1/24.

```powershell
python atlas.py etat
python atlas.py deployer
python atlas.py deployer
python atlas.py etat
python atlas.py nettoyer
python atlas.py etat
```

Le second déploiement a signalé les deux ressources déjà présentes et vérifié leurs configurations. Le dernier état observé indiquait les deux absences. En cas d’interruption, consulter l’état avant de reprendre. Les opérations sur le routeur et l’APIC sont séparées et ne disposent pas d’une annulation automatique commune.

## Incidents et limites du 26/12/2026

- Catalyst Center a d’abord refusé l’authentification avec `401 Unauthorized`. Après actualisation des informations de connexion, les requêtes ont réussi. Python a aussi signalé `CERTIFICATE_VERIFY_FAILED: self-signed certificate in certificate chain`. La vérification TLS a été désactivée pour cet essai en laboratoire.
- Catalyst 8000v a renvoyé `404 Not Found` (HTML OpenResty) sur les lectures RESTCONF dans Postman et Python. Le client SSH a affiché `Connection closed by 131.226.217.182 port 22`. Sur le port 830, PowerShell a renvoyé `TcpTestSucceeded : False`. La cause reste indéterminée. Les niveaux 3 et 5 utilisent donc une Loopback simulée. Le XML NETCONF fourni décrit E07 et ne confirme pas E63 sur un routeur réel.
- APIC a renvoyé `403 Token was invalid (Error: Token timeout)`. Une nouvelle authentification a permis de créer et de relire le tenant sur la sandbox.

## Dépôt

Conserver les sources, le kit sans secrets, les réponses et les preuves expurgées. Exclure `.env`, `venv/`, `__pycache__/`, `*.pyc`, `inventaire.csv` et `rapport_sante*.md`. Vérifier les fichiers indexés avec `git diff --cached --name-only` avant chaque commit.
