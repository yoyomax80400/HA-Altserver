# AltServer pour Home Assistant OS

Add-on Home Assistant OS basé sur le projet deltrivx/AltServer. Il regroupe AltServer-Linux, netmuxd, Anisette v3 et la découverte réseau mDNS pour le sideloading iOS sur le réseau local.

## Installation

1. Dans Home Assistant, ouvre Paramètres → Applications → Boutique.
2. Ouvre le menu en haut à droite, puis Dépôts.
3. Ajoute ce dépôt : https://github.com/yoyomax80400/HA-Altserver.
4. Actualise la boutique, puis installe AltServer.
5. Dans la configuration de l'add-on, définis un mot de passe fort pour le panneau AltServer (il protège l'accès direct au port 8787 ; l'accès via Ingress utilise la session Home Assistant).
6. Démarre l'add-on et ouvre son interface depuis le panneau latéral Home Assistant.

Le package GHCR ha-altserver-haos doit être public pour permettre son téléchargement par Home Assistant sans authentification. Le dépôt GitHub peut rester public tandis que le package GHCR demeure privé.

## Fichiers IPA

Le partage Home Assistant /share est monté dans le conteneur sur /app/ipa. Dépose les fichiers IPA directement à la racine du dossier partagé Home Assistant. Ils apparaîtront dans la liste de l'interface AltServer.

## AltStore Classic — Anisette personnalisé sur le réseau local

À partir de la version 0.2.2, le proxy Anisette écoute sur le réseau local, sur TCP 6970. Dans AltStore Classic, ouvre **Settings → Remote AltServer → Server → Custom** et indique :

`http://IP_LAN_HOME_ASSISTANT:6970`

Remplace IP_LAN_HOME_ASSISTANT par l'adresse IPv4 locale de Home Assistant. Cette URL désigne uniquement l'API Anisette v3 : ce n'est pas l'adresse netmuxd. **N'indique pas le port 27015 dans le champ Anisette Custom.**

Les routes d'administration du proxy (préfixe `/_`) restent accessibles uniquement depuis la machine Home Assistant ; les autres appareils du LAN ne peuvent utiliser que l'API Anisette. N'expose pas le port 6970 sur Internet et ne crée aucune redirection NAT.

Important : ce réglage fournit à AltStore un serveur Anisette personnalisé. Il ne remplace pas l'étape de jumelage ni LocalDevVPN exigés par le flux Remote AltServer d'AltStore. Consulte l'assistant intégré à AltStore Classic pour terminer cette configuration.

## Réseau et SideStore

L'add-on utilise le réseau hôte. L'iPhone et Home Assistant doivent être sur le même réseau local (même VLAN, sans isolation Wi-Fi).

- TCP 27015 : service usbmux/netmuxd pour les connexions réseau compatibles.
- TCP 6970 : API Anisette v3 personnalisée pour AltStore Classic sur le LAN.
- TCP 8787 : panneau web, normalement ouvert via l'Ingress Home Assistant.

Pour SideStore, l'adresse du serveur est l'adresse IP locale de Home Assistant avec le port 27015.

## Données conservées

Les données AltServer, les journaux, les informations Anisette et les enregistrements de jumelage sont conservés dans le volume persistant /data/altserver de l'add-on.

## Limites et sécurité

Le service Anisette sur 6970 est destiné au réseau local. Ne redirige pas les ports 27015, 6970 ou 8787 vers Internet. L'add-on ne transforme pas à lui seul un serveur netmuxd en Remote AltServer complet et ne fournit pas LocalDevVPN.


## SideStore — catalogue Anisette privé
La version 0.2.5 expose `/sidestore-servers.json` sur le port 6970. Dans SideStore → Settings → Anisette Servers, renseigne `http://IP_HOME_ASSISTANT:6970/sidestore-servers.json`, puis actualise les serveurs et sélectionne Home Assistant. Cette liste est générée localement et ne nécessite aucun hébergement public.


Depuis la version 0.2.8, le proxy privilégie les fournisseurs Anisette Mac (`jkcoxson-mac`, puis `sidestore-new`) et conserve les autres fournisseurs en repli. La session WebSocket `/v3/provisioning_session` est relayée vers le même backend que `/v3/client_info` et `/v3/get_headers`, afin de ne pas mélanger deux identités Anisette pendant le provisionnement ADI. Le serveur local intégré est conservé comme dernier recours.
