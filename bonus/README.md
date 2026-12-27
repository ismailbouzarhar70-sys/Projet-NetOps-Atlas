# Trois bonus NetOps · Atlas E63

Extraire le dossier **bonus** à côté de atlas.py. Ne pas remplacer les modules du projet. Les exemples PowerShell partent de la racine Projet-NetOps-Atlas. Conserver les secrets uniquement dans le fichier local .env.

## 1 · Pytest, sans réservation

Dans le terminal PowerShell de VS Code, avec le venv du projet existant :

```powershell
.\venv\Scripts\python.exe -m pip install pytest
.\venv\Scripts\python.exe -m pytest bonus/test_atlas.py -v
```

Les dix cas testent l’export CSV, le rapport sans client, trois valeurs de seuil, le tri des incidents et les alertes, le double déploiement et nettoyage, le modèle Ansible et deux cas Webex. Les tests forcent le Plan B en mémoire, bloquent les requêtes HTTP de requests et créent des réponses fictives dans un dossier temporaire. Ils laissent le vrai dossier planb et .env intacts. Conserver une capture du bilan local dans captures/bonus_pytest.png.

## 2 · Rapport Webex

Créer un espace privé de test réservé au projet, sans destinataires externes. Pour effectuer l’envoi, se connecter à https://developer.webex.com/docs/getting-started avec son compte Webex et récupérer son jeton personnel temporaire. Ne jamais le mettre dans le code, la console, les captures ou .env.exemple. Ajouter ces deux clés au .env local sans modifier les autres lignes.

```dotenv
WEBEX_TOKEN=
WEBEX_ROOM_ID=
```

Renseigner WEBEX_TOKEN. Lister les espaces accessibles et copier uniquement l’identifiant de la ligne du bon espace dans WEBEX_ROOM_ID (sans le nom ni la barre verticale).

```powershell
.\venv\Scripts\python.exe bonus/webex.py --espaces
```

Ouvrir le rapport existant ou lancer python atlas.py sante pour le régénérer avec Catalyst Center actif ou en Plan B. Vérifier sa date, sa source et les données réseau avant tout partage. La commande suivante affiche le fichier sans connexion.

```powershell
.\venv\Scripts\python.exe bonus/webex.py
```

Après vérification de l’espace et du contenu, exécuter une seule fois la commande suivante. Elle publie réellement un message avec rapport_sante.md en pièce jointe via POST /v1/messages. Chaque nouvelle exécution crée un autre message.

```powershell
.\venv\Scripts\python.exe bonus/webex.py --envoyer
```

Ouvrir l’espace et vérifier la pièce jointe. Conserver une capture sans identifiants ni informations privées. En cas de 401, renouveler le jeton. En cas de 403, vérifier les droits de publication. Si la réponse est incertaine, consulter d’abord l’espace pour éviter un doublon. Retirer le jeton de .env après le test.

## 3 · Niveau 4 avec Ansible et cisco.aci

Ansible requiert un poste de contrôle Linux. Sous Windows, utiliser Ubuntu dans WSL. Si WSL est absent, exécuter dans PowerShell administrateur : `wsl --install -d Ubuntu`. Redémarrer si demandé et ouvrir Ubuntu. Les commandes ci-dessous s’exécutent dans Ubuntu avec Python 3.12 ou supérieur (Ubuntu 24.04 par exemple).

```bash
sudo apt update
sudo apt install -y python3-venv
python3 -m venv ~/venv-atlas
source ~/venv-atlas/bin/activate
python -m pip install "ansible>=13,<15" python-dotenv requests
cd /mnt/c/Users/PC/Projet-NetOps-Atlas
ansible-galaxy collection list cisco.aci
ansible-playbook -i localhost, bonus/datacenter.yml --syntax-check
python bonus/aci.py apercu
```

La distribution complète Ansible inclut cisco.aci. Si la collection manque, installer avec `ansible-galaxy collection install cisco.aci`. Lors des prochaines séances, reprendre uniquement l’activation du venv Linux et la commande cd. Le venv Windows reste séparé.

### Fonctionnement

Le lanceur aci.py transmet les identifiants via l’environnement du processus Ansible. Les opérations HTTP du playbook utilisent cisco.aci.aci_rest. Le contrôle local compare tenant.json au modèle de datacenter.py. La vérification lit l’arbre complet et contrôle notamment les rôles consommateur web et fournisseur db du contrat PostgreSQL. Le modèle est fixe pour Atlas-E63. Le premier déploiement envoie un seul POST de configuration si le tenant est absent. Un deuxième passage conforme saute l’écriture. Un modèle existant incompatible provoque un arrêt.

### Essai connecté sur ACI Simulator Always On

Dans .env, vérifier ETUDIANT=E63, PLAN_B=0, APIC_URL=https://sandboxapicdc.cisco.com, APIC_USER et APIC_PASSWORD. Le lanceur limite l’hôte à cette sandbox et le playbook vérifie les certificats indépendamment de VERIFIER_TLS. Si une erreur de certificat survient, vérifier l’adresse et la chaîne de confiance dans Ubuntu. Ne pas désactiver le contrôle pour transmettre les identifiants. Les opérations suivantes agissent sur l’APIC réel.

```bash
python bonus/aci.py lister
python bonus/aci.py deployer
python bonus/aci.py deployer
python bonus/aci.py verifier
```

Vérifier la cible personnelle avant déploiement. Conserver une capture du second bilan (changed=0 attendu), puis du tenant dans APIC. Après le test, supprimer uniquement son propre tenant. La suppression inclut ses enfants, y compris les éventuels objets supplémentaires. Le lanceur demande de retaper Atlas-E63.

```bash
python bonus/aci.py supprimer
python bonus/aci.py lister
```

Confirmer l’absence du tenant avant de terminer la réservation. Éviter de lancer simultanément atlas.py et le playbook sur le même tenant.

## Preuves et dépôt

Les essais hors ligne ne remplacent pas les preuves de l’APIC et du message Webex. Ajouter uniquement les captures réalisées et expurgées. Depuis PowerShell, vérifier avant le commit :

```powershell
git check-ignore .env
git add bonus/
git diff --cached --name-only
```

Ajouter les captures choisies par leur nom. Vérifier la liste et le contenu avant de lancer `git commit -m "Bonus : pytest, Ansible ACI et rapport Webex"` puis `git push`.
