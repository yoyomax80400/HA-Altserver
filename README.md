# AltServer pour Home Assistant OS

Add-on Home Assistant OS basé sur le projet deltrivx/AltServer. Il regroupe AltServer-Linux, netmuxd, Anisette v3 et la découverte réseau mDNS pour le sideloading iOS sur le réseau local.

## Installation

1. Dans Home Assistant, ouvre Paramètres → Modules complémentaires → Boutique.
2. Ouvre le menu en haut à droite, puis Dépôts.
3. Ajoute ce dépôt : https://github.com/yoyomax80400/HA-Altserver.
4. Actualise la boutique, puis installe AltServer.
5. Dans la configuration de l'add-on, définis un mot de passe fort pour le panneau AltServer.
6. Démarre l'add-on et ouvre son interface depuis le panneau latéral Home Assistant.

Avant le premier build, crée un Personal Access Token (classic) GitHub avec le scope write:packages, puis ajoute-le dans Settings → Secrets and variables → Actions → New repository secret sous le nom GHCR_TOKEN. Ne partage jamais ce token dans une conversation. Après la première publication, rends le package GHCR ha-altserver-haos public (Package settings → Change visibility → Public) pour que Home Assistant puisse le télécharger sans authentification. Le dépôt GitHub peut rester public.

## Fichiers IPA

Le partage Home Assistant /share est monté dans le conteneur sur /app/ipa. Dépose les fichiers IPA directement à la racine du dossier partagé Home Assistant. Ils apparaîtront dans la liste de l'interface AltServer.

## Connexion iOS

Le serveur utilise le réseau hôte. L'iPhone et Home Assistant doivent être sur le même réseau local (même VLAN, sans isolation Wi-Fi).

- TCP 27015 : service usbmux/netmuxd pour les connexions iOS.
- TCP 8787 : panneau web, normalement ouvert via l'Ingress Home Assistant.
- Le panneau web demande le mot de passe défini dans les options de l'add-on.

Pour SideStore, l'adresse du serveur est l'adresse IP locale de Home Assistant avec le port 27015.

## Données conservées

Les données AltServer, les journaux, les informations Anisette et les enregistrements de jumelage sont conservés dans le volume persistant /data/altserver de l'add-on.

## Limites et sécurité

L'add-on fournit le serveur réseau et les outils de gestion. Il ne rend pas possible le rafraîchissement automatique en arrière-plan d'AltStore lorsque l'appareil iOS n'est pas connecté au serveur. Les renouvellements via alt-refresh nécessitent un appareil joignable et correctement jumelé.

Ne redirige pas les ports 27015 ou 8787 vers Internet. L'usage prévu est le réseau local.
