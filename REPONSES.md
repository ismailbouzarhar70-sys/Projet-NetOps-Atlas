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
