# Documentation AltServer — add-on Home Assistant

Version documentée : 0.2.8.

## Configuration

Dans les options de l'add-on, renseigne un mot de passe fort pour l'interface Web. Ce mot de passe est distinct du mot de passe Apple. Depuis la version 0.2.3, Home Assistant Ingress utilise sa propre session authentifiée et ne demande pas ce second mot de passe ; le mot de passe de l'add-on reste demandé pour un accès direct au port 8787 sur le LAN.

Le partage Home Assistant /share est monté directement dans le conteneur sous /app/ipa. Les fichiers IPA doivent être placés à la racine de /share, pas dans un sous-dossier.

## Réseau

L'add-on utilise host_network: true, nécessaire pour que netmuxd et la découverte réseau puissent communiquer sur le LAN.

- TCP 27015 : service usbmux/netmuxd.
- TCP 6970 : API Anisette v3 destinée à AltStore Classic Custom.
- TCP 8787 : interface Web servie par l'add-on et intégrée à Home Assistant via Ingress.

L'API Anisette écoute sur 0.0.0.0:6970 pour que l'iPhone puisse l'atteindre sur le réseau local. Les routes de contrôle dont le chemin commence par /_ sont filtrées pour les clients non locaux. N'expose pas ce port sur Internet ; aucune redirection NAT ne doit être configurée.

## AltStore Classic — serveur Anisette personnalisé

Dans AltStore Classic, ouvre Settings → Remote AltServer → Server → Custom et saisis :

`http://IP_LAN_HOME_ASSISTANT:6970`

Remplace IP_LAN_HOME_ASSISTANT par l'adresse IPv4 locale de Home Assistant. Ce champ attend l'URL de l'API Anisette, pas le port netmuxd 27015.

Ce réglage ne fournit que l'API Anisette. Il ne remplace pas le jumelage et LocalDevVPN du flux Remote AltServer officiel. Suis l'assistant de configuration intégré à AltStore Classic pour ces étapes supplémentaires. Si LocalDevVPN n'est pas disponible pour ton compte/région, le serveur Anisette personnalisé seul ne suffira pas à activer Remote AltServer.

## Persistance

Home Assistant fournit le volume persistant /data. Le script de démarrage y place les répertoires AltServer et le jumelage :

- /data/altserver
- /data/altserver/log
- /data/altserver/lockdown
- /data/altserver/anisette
- /data/altserver/netmuxd

Le workflow retire la déclaration VOLUME du Dockerfile upstream dans son checkout de build afin que les volumes anonymes Docker de l'image d'origine ne prennent pas le dessus sur la persistance gérée par Home Assistant.

## Build et publication

Le workflow .github/workflows/build-image.yml :

1. récupère le dépôt upstream deltrivx/AltServer avec ses sous-modules ;
2. construit l'image upstream localement (aucun pull de ghcr.io/deltrivx/altserver) ;
3. applique un correctif pour exposer uniquement l'API Anisette au LAN et bloquer les routes d'administration ;
4. construit l'image d'add-on en ajoutant l'interface Home Assistant ;
5. publie les tags de version, SHA et latest dans le GHCR de ce dépôt.

Le tag de l'image doit correspondre à la version indiquée dans altserver/config.yaml. Le package GHCR ha-altserver-haos doit être public pour que Home Assistant puisse télécharger l'image sans identifiants.

## Dépannage

- Image introuvable / erreur 401 GHCR : vérifie que le package ha-altserver-haos est public.
- Anisette inaccessible depuis l'iPhone : vérifie que l'iPhone et Home Assistant sont sur le même réseau/VLAN et que TCP 6970 n'est pas bloqué.
- Aucun appareil détecté via netmuxd : vérifie le même VLAN, l'absence d'isolation Wi-Fi et l'accès LAN au port TCP 27015.
- Panneau inaccessible dans Home Assistant : vérifie que le proxy Ingress est la source de la requête (172.30.32.2), puis consulte les journaux ha-web. Depuis la version 0.2.3, les requêtes Ingress ne déclenchent plus de demande HTTP Basic supplémentaire.
- Accès direct à http://IP_HOME_ASSISTANT:8787 : le mot de passe configuré dans les options de l'add-on reste obligatoire.
- IPA absente de la liste : place le fichier directement dans le dossier /share de Home Assistant.


## Catalogue SideStore privé
Le proxy expose `GET /sidestore-servers.json` sur le port LAN 6970. Cette route renvoie un catalogue SideStore contenant l'adresse Anisette construite dynamiquement à partir de l'en-tête Host de la requête. Dans SideStore, utiliser `http://IP_HOME_ASSISTANT:6970/sidestore-servers.json` comme Server List URL. Le catalogue et l'API restent hébergés localement ; aucun fichier de liste public ni aucune adresse IP locale n'est stocké dans le dépôt.


## Backend Anisette et provisionnement SideStore
Depuis la version 0.2.8, les fournisseurs Mac `jkcoxson-mac` et `sidestore-new` sont sélectionnés avant les backends Android-ADI. Le backend `npeg` et le serveur local intégré restent disponibles en repli, mais ne sont plus prioritaires pour le provisionnement SideStore.

La route `GET /v3/provisioning_session` avec `Upgrade: websocket` est désormais relayée vers le même fournisseur que les routes HTTP `/v3/client_info` et `/v3/get_headers`. SideStore reçoit ainsi les informations client et réalise son provisionnement ADI auprès d'une identité cohérente, sans mélanger un fournisseur distant et le serveur local `127.0.0.1:6969`.

Le build vérifie également la syntaxe du proxy upstream après application du correctif, et pas seulement celle du script de patch.
