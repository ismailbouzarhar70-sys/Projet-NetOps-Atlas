Projet NetOps Atlas — Niveau 0 · Découverte avec Postman
1. Quelle méthode permet d’obtenir le jeton et pourquoi ?
Catalyst Center utilise POST /dna/system/api/v1/auth/token avec Basic Auth sur HTTPS. Le contrôleur vérifie les identifiants et émet un jeton temporaire. Cette opération crée un jeton, alors que GET sert à consulter une ressource.
2. Comment utiliser le jeton et que faire à son expiration ?
Les requêtes suivantes transmettent le jeton dans l’en-tête X-Auth-Token. À son expiration, le contrôleur peut répondre 401 Unauthorized. Il faut alors demander un nouveau jeton et remplacer l’ancienne valeur dans Postman.
3. Combien d’équipements compte le campus et lesquels sont injoignables ?
Après désactivation du filtre hostname, l’inventaire a renvoyé 4 équipements. Les quatre champs reachabilityStatus avaient la valeur Reachable. Au moment du test, les 4 équipements étaient joignables et aucun n’était injoignable.
4. Que renvoie la requête sans jeton ?
Après désactivation de l’en-tête X-Auth-Token, la même requête GET a renvoyé 401 Unauthorized avec le corps JSON {"message":"Unauthorized"}. Le contrôleur refuse de transmettre l’inventaire en l’absence d’une authentification valide.
5. Que signifient les codes HTTP ?
Code	Signification
200 OK	La requête a réussi. Pour notre GET, la réponse contient les données demandées.
201 Created	Le serveur a créé une ou plusieurs ressources.
204 No Content	L’opération a réussi et la réponse ne contient aucun corps.
401 Unauthorized	L’authentification est absente ou invalide.
404 Not Found	Le serveur n’a pas trouvé la ressource demandée.
6. Où se trouve la liste des équipements et quels champs sont utiles ?
La clé response contient un tableau JSON. Chaque objet représente un équipement.
- hostname donne son nom, par exemple sw1.
- managementIpAddress indique son adresse IP de gestion.
- reachabilityStatus indique si le contrôleur peut le joindre.
Analyse d’une requête réussie · Recherche de sw1
Élément	Observation
Méthode	GET, pour consulter l’inventaire
URL	https://sandboxdnac.cisco.com/dna/intent/api/v1/network-device?hostname=sw1
Paramètre	hostname=sw1 limite la recherche à ce nom.
En-têtes	X-Auth-Token transmet le jeton confidentiel. Accept: */* accepte tout type de réponse.
Corps de la requête	Vide, le filtre figure dans l’URL.
Statut	200 OK
Temps et taille affichés par Postman	242 ms et 2,38 Ko
Corps de la réponse	Le tableau JSON response contient le commutateur recherché.
Extrait des champs observés dans la réponse filtrée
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
Niveau 1 — Inventaire automatique avec Python
1. À quoi sert le paramètre timeout ?
Dans commun.py, DELAI vaut 15 secondes. Avec timeout=DELAI, Requests limite l’attente pour établir la connexion puis l’attente entre deux lectures de données. La durée totale peut dépasser 15 secondes. Sans délai explicite, le script risque de rester bloqué indéfiniment si la sandbox cesse de répondre.
2. Que fait raise_for_status() ?
Cette méthode lève une exception HTTPError pour les réponses HTTP 4xx ou 5xx. Elle permet de traiter l’erreur avant de lire le JSON. Lors du test avec un mot de passe incorrect, la fonction executer() de commun.py a affiché « 401 : identifiants refusés, vérifiez le fichier .env » sans trace Python.
3. Pourquoi conserver les mots de passe dans .env ?
Le fichier local .env sépare les identifiants du code partagé. Son exclusion via .gitignore évite de l’ajouter par inadvertance au dépôt. Le fichier reste en clair sur le poste. Seul le modèle .env.exemple, sans secret, doit être partagé.
4. Quel risque présente verify=False en production ?
La connexion reste chiffrée, mais le client ne vérifie plus l’identité du serveur. Un intermédiaire pourrait se faire passer pour le contrôleur, récupérer les identifiants ou le jeton et falsifier l’inventaire. En production, il faut activer la vérification TLS et configurer une autorité de certification de confiance.
Résultats observés
Le script a affiché quatre commutateurs joignables et annoncé la création de inventaire.csv. Le fichier utilise le point-virgule comme séparateur.
Nom	Adresse IP	Modèle	Version	État
sw1	10.10.20.175	C9KV-UADP-8P	17.12.1prd9	Reachable
sw2	10.10.20.176	C9KV-UADP-8P	17.12.1prd9	Reachable
sw3	10.10.20.177	C9KV-UADP-8P	17.12.1prd9	Reachable
sw4	10.10.20.178	C9KV-UADP-8P	17.12.1prd9	Reachable