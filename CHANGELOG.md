# Changelog

## 0.2.7
- Relaye le WebSocket SideStore `/v3/provisioning_session` vers le serveur Anisette v3 natif du conteneur (`127.0.0.1:6969`) pour permettre le provisionnement ADI.
- Conserve le proxy multi-backend pour les requêtes Anisette HTTP classiques et le catalogue SideStore privé.

## 0.2.6
- Donne la priorité au backend Anisette `npeg` (nythepegasus / Mac ADI), signalé fonctionnel dans un contournement SideStore 0.7.0, et rétrograde `sidestore-new` après les erreurs ADI `-45061`.
- Conserve les autres backends comme solutions de repli.

## 0.2.5
- Ajoute un catalogue Anisette privé SideStore sur `/sidestore-servers.json`, généré depuis l'en-tête Host afin de ne pas publier l'adresse LAN dans GitHub.

## 0.2.4
- Corrige les réponses Anisette pour iOS 27 en normalisant uniquement le jeton `macOS;` vers `Mac OS X;` dans `X-MMe-Client-Info`.
- Conserve le modèle Mac, la version, le build, le suffixe AuthKit et les autres champs Anisette.

## 0.2.3
- Corrige l'authentification du panneau Web derrière Home Assistant Ingress : les requêtes du proxy Supervisor utilisent la session Home Assistant sans déclencher un second défi HTTP Basic.
- Conserve le mot de passe pour les accès directs au port 8787 sur le réseau local.

## 0.2.2
- Écoute du proxy Anisette sur le réseau local afin de permettre l'utilisation de son URL personnalisée dans AltStore Classic.
- Protection des routes de contrôle du proxy Anisette : elles restent limitées aux connexions locales.
- Documentation du port 6970 et distinction avec netmuxd sur le port 27015.
- Ajout d'une validation du correctif appliqué aux sources upstream.

## 0.2.1
- Place la configuration de l'add-on dans le dossier altserver/, comme attendu par le dépôt Home Assistant.
- Déplace le workflow de build dans .github/workflows/ afin que GitHub Actions le détecte.
- Construit l'image AltServer upstream depuis les sources avec les sous-modules.
- Retire la déclaration de volumes Docker upstream dans le checkout de build pour laisser Home Assistant gérer la persistance.
- Publie l'image versionnée dans le GHCR du dépôt.

## 0.2.0
- Première version du wrapper Home Assistant.
- Ajout du panneau Web protégé par mot de passe.
- Ajout des chemins persistants sous /data.
