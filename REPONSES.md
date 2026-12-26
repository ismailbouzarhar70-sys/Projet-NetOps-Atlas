# Projet NetOps Atlas — Niveau 0 · Découverte avec Postman

## 1. Quelle méthode permet d’obtenir le jeton et pourquoi ?

Catalyst Center utilise `POST /dna/system/api/v1/auth/token` avec Basic Auth sur HTTPS. Le contrôleur vérifie les identifiants et émet un jeton temporaire. Cette opération crée un jeton, alors que GET sert à consulter une ressource.

## 2. Comment utiliser le jeton et que faire à son expiration ?

Les requêtes suivantes transmettent le jeton dans l’en-tête `X-Auth-Token`. À son expiration, le contrôleur peut répondre `401 Unauthorized`. Il faut alors demander un nouveau jeton et remplacer l’ancienne valeur dans Postman.

## 3. Combien d’équipements compte le campus et lesquels sont injoignables ?

Après désactivation du filtre `hostname`, l’inventaire a renvoyé **4 équipements**. Les quatre champs `reachabilityStatus` avaient la valeur `Reachable`. Au moment du test, les 4 équipements étaient joignables et aucun n’était injoignable.

## 4. Que renvoie la requête sans jeton ?

Après désactivation de l’en-tête `X-Auth-Token`, la même requête GET a renvoyé `401 Unauthorized` avec le corps JSON `{"message":"Unauthorized"}`. Le contrôleur refuse de transmettre l’inventaire en l’absence d’une authentification valide.

## 5. Que signifient les codes HTTP ?

| Code | Signification |
|---|---|
| 200 OK | La requête a réussi. Pour notre GET, la réponse contient les données demandées. |
| 201 Created | Le serveur a créé une ou plusieurs ressources. |
| 204 No Content | L’opération a réussi et la réponse ne contient aucun corps. |
| 401 Unauthorized | L’authentification est absente ou invalide. |
| 404 Not Found | Le serveur n’a pas trouvé la ressource demandée. |

## 6. Où se trouve la liste des équipements et quels champs sont utiles ?

La clé `response` contient un tableau JSON. Chaque objet représente un équipement.

- `hostname` donne son nom, par exemple `sw1`.
- `managementIpAddress` indique son adresse IP de gestion.
- `reachabilityStatus` indique si le contrôleur peut le joindre.

## Analyse d’une requête réussie · Recherche de sw1

| Élément | Observation |
|---|---|
| Méthode | GET, pour consulter l’inventaire |
| URL | `https://sandboxdnac.cisco.com/dna/intent/api/v1/network-device?hostname=sw1` |
| Paramètre | `hostname=sw1` limite la recherche à ce nom. |
| En-têtes | `X-Auth-Token` transmet le jeton confidentiel. `Accept: */*` accepte tout type de réponse. |
| Corps de la requête | Vide, le filtre figure dans l’URL. |
| Statut | 200 OK |
| Temps et taille affichés par Postman | 242 ms et 2,38 Ko |
| Corps de la réponse | Le tableau JSON `response` contient le commutateur recherché. |

Extrait des champs observés dans la réponse filtrée

```json
{
  "response": [
    {
      "hostname": "sw1",
      "family": "Switches and Hubs",
      "type": "Cisco Catalyst 9000 UADP 8 Port Virtual Switch",
      "collectionStatus": "Managed"
    }
  ]
}
```

# Niveau 1 — Inventaire automatique avec Python

## 1. À quoi sert le paramètre timeout ?

Dans `commun.py`, `DELAI` vaut 15 secondes. Avec `timeout=DELAI`, Requests limite l’attente pour établir la connexion puis l’attente entre deux lectures de données. La durée totale peut dépasser 15 secondes. Sans délai explicite, le script risque de rester bloqué indéfiniment si la sandbox cesse de répondre.

## 2. Que fait raise_for_status() ?

Cette méthode lève une exception `HTTPError` pour les réponses HTTP 4xx ou 5xx. Elle permet de traiter l’erreur avant de lire le JSON. Lors du test avec un mot de passe incorrect, la fonction `executer()` de `commun.py` a affiché « 401 : identifiants refusés, vérifiez le fichier .env » sans trace Python.

## 3. Pourquoi conserver les mots de passe dans .env ?

Le fichier local `.env` sépare les identifiants du code partagé. Son exclusion via `.gitignore` évite de l’ajouter par inadvertance au dépôt. Le fichier reste en clair sur le poste. Seul le modèle `.env.exemple`, sans secret, doit être partagé.

## 4. Quel risque présente verify=False en production ?

La connexion reste chiffrée, mais le client ne vérifie plus l’identité du serveur. Un intermédiaire pourrait se faire passer pour le contrôleur, récupérer les identifiants ou le jeton et falsifier l’inventaire. En production, il faut activer la vérification TLS et configurer une autorité de certification de confiance.

## Résultats observés

Le script a affiché quatre commutateurs joignables et annoncé la création de `inventaire.csv`. Le fichier utilise le point-virgule comme séparateur.

| Nom | Adresse IP | Modèle | Version | État |
|---|---|---|---|---|
| sw1 | 10.10.20.175 | C9KV-UADP-8P | 17.12.1prd9 | Reachable |
| sw2 | 10.10.20.176 | C9KV-UADP-8P | 17.12.1prd9 | Reachable |
| sw3 | 10.10.20.177 | C9KV-UADP-8P | 17.12.1prd9 | Reachable |
| sw4 | 10.10.20.178 | C9KV-UADP-8P | 17.12.1prd9 | Reachable |

# Niveau 2 — Superviser le campus

## 1. Les trois ressources ont-elles la même structure JSON ?

Toutes contiennent un tableau `response`, mais ses éléments diffèrent.

- Dans `network-health`, le premier objet fournit directement `healthScore`, `totalCount` et `goodCount`. Le score observé est de 100/100 pour 4 équipements en bonne santé.
- Dans `client-health`, il faut sélectionner le site global, parcourir `scoreDetail` et lire `scoreCategory.value` pour distinguer `WIRED` et `WIRELESS`. Chaque catégorie affiche `clientCount = 0` et `scoreValue = -1`, ce qui indique une absence de clients. Cette réponse est la plus difficile à lire à cause des tableaux et objets imbriqués.
- Dans `issues`, chaque élément représente un incident. Lors du test, `response` était vide et `totalCount` valait `"0"`. Aucun incident ouvert ne figurait dans la réponse.

## 2. Combien de requêtes faut-il et comment accélérer un rapport toutes les cinq minutes ?

En mode connecté, une exécution réussie effectue **5 requêtes HTTP**. Un POST obtient le jeton, puis quatre GET récupèrent l’inventaire, la santé du réseau, la santé des clients et les incidents.

Un processus qui reste actif entre deux rapports pourrait conserver le jeton en mémoire jusqu’à son expiration. Les cycles suivants demanderaient alors quatre requêtes tant que le jeton reste valide. Après authentification, les quatre lectures indépendantes pourraient aussi être lancées en parallèle, dans les limites de l’API. Cela réduit le temps d’attente sans réduire le nombre de GET.

## 3. Qu’apporte Catalyst Center par rapport à SNMP ?

Avec SNMP, un outil de supervision peut interroger les compteurs de chaque équipement et recevoir des notifications. Il doit ensuite rapprocher ces mesures pour obtenir une vue du campus. Catalyst Center centralise ces données et expose déjà des scores de santé, des informations sur les clients et des incidents classés par priorité. Le script peut ainsi repérer un incident critique à l’échelle du campus, tandis que les compteurs SNMP restent utiles pour examiner une interface précise.

## Vérification du seuil d’alerte

Le rapport réel au seuil de 80 indique un score de 100/100, quatre commutateurs joignables et aucun incident ouvert. Aucune alerte ne se déclenche. À score égal au seuil, la condition stricte `score < seuil` reste fausse.

Pour vérifier le déclenchement, la commande `python sante.py --seuil 100 --simulation` utilise un score fictif de 95/100. Le rapport de simulation affiche « Santé du réseau à 95/100, sous le seuil de 100. » Cette mesure est un cas de test distinct des observations du campus.

# Niveau 3 — Routeur IOS XE · E63 · Plan B

## 1. Que se passe-t-il lors de deux créations successives ?

En plan B, le script écrit une configuration locale et ne reçoit aucun code HTTP. Le premier appel crée Loopback163. Si on répète la même commande avant la suppression, le script doit indiquer « déjà présente » et conserver une seule interface. C’est l’idempotence du PUT.

En RESTCONF, un PUT qui crée une ressource absente renvoie normalement `201 Created`. Si elle existe déjà, un remplacement réussi peut renvoyer `204 No Content` ou `200 OK`. Ces codes sont théoriques ici. Le `404 Not Found` observé concernait les lectures GET.

## 2. Quelle différence entre PUT, PATCH et POST ?

- **PUT** crée ou remplace la configuration à une adresse précise. Ici, la cible est `ietf-interfaces:interfaces/interface=Loopback163`.
- **PATCH** modifie une partie de la configuration, par exemple la description, sans remplacer les autres champs. Les possibilités de création dépendent du format de PATCH pris en charge.
- **POST** crée une entrée sous la ressource parente. Une nouvelle création avec la même clé peut échouer si l’entrée existe déjà.

## 3. RESTCONF et NETCONF utilisent-ils le même modèle YANG ?

Dans ce projet, les deux utilisent le modèle `ietf-interfaces` complété par `ietf-ip` pour IPv4. Le JSON et le XML représentent le nom, la description, le type, l’activation, l’adresse et le masque.

Les données observées correspondent à deux interfaces différentes. La simulation locale contient Loopback163 avec 10.100.63.1/32. Le XML enregistré par le formateur décrit l’exemple E07 avec 10.100.7.1/32. Il permet de comparer la structure des données, mais ne confirme pas la configuration E63 sur le routeur.

## 4. Que montre la commande SSH ?

La connexion SSH a été fermée sur le port 22 avant l’accès à la console. La commande `show running-config interface Loopback163` n’a donc pas pu être exécutée. Si la configuration E63 était appliquée sur le routeur, on s’attendrait à retrouver les lignes suivantes (exemple théorique).

```text
interface Loopback163
 description Projet Atlas - etudiant E63
 ip address 10.100.63.1 255.255.255.255
```

## Contrôle du nettoyage local

La lecture initiale affichait cinq interfaces. Après création, elle en affichait six, dont Loopback163. La dernière lecture en plan B montre à nouveau les cinq interfaces initiales, dont Loopback0 et Loopback107. Loopback163 est absente.

# Niveau 4 — Datacenter Cisco ACI · Atlas-E63

## 1. Que se passe-t-il si on relance le déploiement ?

Le script envoie le modèle complet dans un seul POST de configuration à `/api/mo/uni.json`, puis relit le tenant. Lorsque le tenant existait déjà, le terminal a affiché « Atlas-E63 déjà présent, modèle réappliqué. » Après recréation, il a affiché « Atlas-E63 créé. » Dans les deux cas, la vérification a retrouvé les objets et les relations attendus. Réappliquer le même modèle conserve la configuration sans créer de doublon. Cette idempotence permet de relancer une opération en cas de doute sur son résultat.

## 2. Qui fournit le contrat et que devient un flux HTTP de web vers db ?

L’EPG `db` fournit le contrat `web-vers-db` via `fvRsProv`. L’EPG `web` le consomme via `fvRsCons`. Le sujet `sql` utilise le filtre `postgresql`, dont l’entrée `tcp-5432` autorise TCP à destination du port 5432. Avec cette seule politique, un flux HTTP vers TCP 80 est bloqué. C’est le comportement attendu d’après le filtre. Aucun essai de trafic applicatif n’a été réalisé.

## 3. Comment retrouver les objets JSON dans l’interface APIC ?

La vue Summary du tenant Atlas-E63 affiche une VRF, un Bridge Domain et deux EPG. Ces nombres correspondent aux objets enfants du JSON envoyé à l’APIC. La relecture par Python a permis de vérifier les noms et les relations.

| Vue APIC | Classes du modèle | Configuration vérifiée |
|---|---|---|
| Networking | `fvCtx`, `fvBD`, `fvSubnet` | Le domaine `bd-boutique` est associé à `vrf-prod` et contient la passerelle `10.163.1.1/24`. |
| Application Profiles | `fvAp`, `fvAEPg` | L’application `boutique` regroupe `web` et `db`, tous deux rattachés à `bd-boutique`. |
| Contracts | `vzBrCP`, `vzSubj`, `vzFilter`, `vzEntry` | Le contrat `web-vers-db` associe le sujet `sql` au filtre PostgreSQL. |

## 4. Comment comparer cette approche à celle du niveau 3 ?

Au niveau 3, la configuration cible une interface précise du routeur IOS XE, Loopback163, avec son adresse et son masque. Au niveau 4, le modèle décrit une intention à l’échelle de l’application. Les serveurs web doivent pouvoir joindre la base de données sur TCP 5432. L’APIC traduit les relations entre EPG, contrat et filtre en règles applicables par les équipements de la fabric.
