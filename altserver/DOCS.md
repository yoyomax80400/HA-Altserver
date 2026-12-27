# Documentation AltServer — add-on Home Assistant

## Configuration

Dans les options de l'add-on, renseigne un mot de passe fort pour l'interface Web. Ce mot de passe est distinct du mot de passe Apple.

Le partage Home Assistant /share est monté directement dans le conteneur sous /app/ipa. Les fichiers IPA doivent être placés à la racine de /share, pas dans un sous-dossier.

## Réseau

L'add-on utilise host_network: true, nécessaire pour que netmuxd et la découverte réseau puissent communiquer sur le LAN.

- TCP 27015 : accès réseau iOS/usbmux.
- TCP 8787 : interface Web servie par l'add-on et intégrée à Home Assistant via Ingress.

L'iPhone doit être sur le même réseau local que Home Assistant. Désactive l'isolation des clients Wi-Fi pour ce réseau. N'expose pas ces ports sur Internet.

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
3. construit l'image d'add-on en ajoutant l'interface Home Assistant ;
4. publie les tags de version, SHA et latest dans le GHCR de ce dépôt.

Avant le premier build, crée un Personal Access Token (classic) GitHub avec le scope write:packages et ajoute-le dans Settings → Secrets and variables → Actions sous le nom GHCR_TOKEN. Ne partage pas ce token dans une conversation. Le tag de l'image doit correspondre à la version indiquée dans altserver/config.yaml. Après la première publication, rends le package GHCR ha-altserver-haos public dans Package settings → Change visibility → Public. Le dépôt GitHub peut rester public tandis que le package GHCR demeure privé.

## Dépannage

- Image introuvable / erreur 401 GHCR : vérifie que le package ha-altserver-haos existe et qu'il est public.
- Aucun appareil détecté : vérifie le même VLAN, l'absence d'isolation Wi-Fi et l'accès LAN au port TCP 27015.
- Panneau inaccessible : vérifie le mot de passe configuré et les journaux de l'add-on.
- IPA absente de la liste : place le fichier directement dans le dossier /share de Home Assistant.
