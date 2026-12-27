# AltServer for Home Assistant OS

Add-on Home Assistant OS qui encapsule l'image communautaire
`ghcr.io/deltrivx/altserver` et ajoute une petite interface Web protégée
pour les diagnostics, l'installation d'IPA et le renouvellement manuel.

> **État : prototype communautaire à valider sur ton installation.**
> Ce dépôt n'est ni officiel Apple, ni officiel AltStore, ni affilié au projet
> upstream. Il n'a pas encore été testé sur ton iPhone iOS 27.2.1.

## Prérequis

- Home Assistant OS avec Supervisor.
- Hôte **amd64** (cas habituel d'une VM Home Assistant OS sur Proxmox).
- iPhone et Home Assistant sur le même LAN Wi-Fi/Ethernet, sans isolation Wi-Fi.
- Le multicast/mDNS doit pouvoir circuler entre les deux.
- Accès Internet sortant depuis Home Assistant pour l'authentification Apple.

L'image upstream publie actuellement son build Docker pour `linux/amd64` uniquement.
Ce dépôt limite donc volontairement l'add-on à `amd64`.

## Installation

1. Crée un dépôt GitHub personnel et pousse le contenu de ce dossier.
2. Dans `repository.yaml`, remplace `REPLACE_WITH_YOUR_USERNAME` par ton identifiant GitHub.
3. Dans Home Assistant : **Paramètres → Applications → Magasins d'applications → ⋮ → Dépôts**.
4. Ajoute l'URL HTTPS de ton dépôt GitHub.
5. Ouvre le magasin, sélectionne **AltServer**, puis installe.
6. Dans la configuration de l'application, définis un mot de passe Web fort.
7. Démarre l'application et ouvre son panneau **AltServer** dans Home Assistant.

## Déposer les IPA

L'application expose le partage Home Assistant `/share` dans le conteneur.
Dépose tes fichiers `.ipa` dans le dossier partagé Home Assistant `share/` ; ils seront visibles dans `/app/ipa` dans le conteneur.

Tu peux utiliser Samba, File editor ou un autre outil qui écrit dans le dossier `share`.

## Utilisation

Le panneau permet de :
- vérifier les appareils détectés ;
- consulter l'état du jumelage ;
- lancer un diagnostic Anisette ;
- installer un IPA présent dans le partage monté `/app/ipa/` ;
- lancer un renouvellement manuel ;
- consulter les journaux AltServer.

L'installation demande l'identifiant Apple et le mot de passe au moment de l'action.
L'interface ne les enregistre pas dans les options de l'add-on.

## Réseau et sécurité

- `host_network: true` est utilisé pour permettre la découverte réseau/mDNS.
- Le port TCP `27015` est utilisé par le service netmuxd sur le LAN.
- Anisette `6969` et son proxy `6970` restent internes au conteneur.
- L'interface Web utilise un mot de passe distinct et est disponible via l'Ingress HA.
- **Ne redirige pas les ports 27015, 6969, 6970 ou 8787 depuis Internet.**
- N'expose pas l'interface via ton domaine ou ton VPN sans ajouter une couche d'accès
  strictement contrôlée.
- Le mot de passe Apple est transmis au processus AltServer pendant l'installation.
  Utilise un mot de passe d'application si le flux AltServer/Apple le permet pour ton compte,
  et évite les réseaux non fiables.

## Limites importantes

1. Le projet upstream `deltrivx/AltServer` indique un fonctionnement réseau sans
   passthrough USB, mais cela ne garantit pas la réussite de chaque jumelage iOS.
2. En cas d'échec du jumelage automatique, le projet upstream prévoit une procédure
   alternative avec un fichier `.mobiledevicepairing` généré par un outil externe.
3. Le renouvellement Wi-Fi dépend du jumelage et de la disponibilité de l'appareil sur
   le même réseau local.
4. Ce dépôt fournit une interface de contrôle minimale ; il ne remplace pas AltStore
   et ne garantit pas la compatibilité avec iOS 27.2.1.
5. Le dépôt upstream et son image `latest` peuvent évoluer indépendamment de ce projet.

## Dépannage

- Vérifie les journaux de l'application dans Home Assistant.
- Vérifie que l'iPhone et Home Assistant sont sur le même VLAN/LAN.
- Désactive l'isolation des clients Wi-Fi sur le point d'accès.
- Autorise mDNS/Bonjour (UDP 5353) entre Wi-Fi et Ethernet.
- Si l'appareil n'apparaît pas, teste la connexion au serveur sur TCP 27015 depuis le LAN.
- Ne publie pas les journaux ou fichiers de jumelage : ils peuvent contenir des informations
  sensibles.

## Sources upstream

- https://github.com/deltrivx/AltServer
- https://github.com/NyaMisty/AltServer-Linux
- https://github.com/jkcoxson/netmuxd
- https://github.com/Dadoum/anisette-v3-server

## Licence

Les fichiers d'intégration de ce dépôt sont publiés sous MIT. Les composants upstream
conservent leurs licences respectives.
