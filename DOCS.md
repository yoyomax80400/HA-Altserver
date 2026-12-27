# AltServer — documentation de l'application

## Configuration

Un mot de passe Web est obligatoire. Il protège le panneau de contrôle de l'add-on.
Il ne s'agit pas du mot de passe Apple.

Le service est lancé en réseau hôte (`host_network: true`) pour la découverte iOS.
Le port TCP 27015 est utilisé sur le LAN. Les services Anisette 6969/6970 restent
sur `127.0.0.1` dans le conteneur upstream.

## Fichiers

- Répertoire persistant des données : `/app/data`
- Données de jumelage : `/var/lib/lockdown`
- Journaux upstream : `/app/data/log`
- Répertoire IPA : `/app/ipa`

## Panneau de contrôle

L'interface utilise l'Ingress Home Assistant sur le port 8787.
Elle exécute uniquement une liste fermée de commandes upstream :
`alt-devices`, `alt-pair`, `alt-anisette`, `alt-logs altserver`,
`alt-refresh` et `alt-install`.

Les fichiers IPA sont choisis par nom dans le répertoire dédié ; les chemins
fournis par le navigateur ne sont jamais exécutés.

## Réseau

Le mode `AVAHI_MODE=auto` suit le comportement du projet upstream :
si un service occupe déjà UDP 5353, l'Avahi embarqué est désactivé afin
d'éviter un conflit en réseau hôte. Dans ce cas, l'accès direct au serveur
peut être nécessaire selon le client iOS.

Ne pas publier le panneau, netmuxd ou Anisette sur Internet.
