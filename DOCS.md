# AltServer — application Home Assistant

## Construction de l'image

L'image est construite par `.github/workflows/build-image.yml` : le workflow checkout le dépôt upstream `deltrivx/AltServer`, construit son image source en local, puis ajoute les fichiers de l'intégration HA et publie le résultat dans le GHCR du dépôt utilisateur.

L'application HA consomme une image précompilée via la clé `image:`. `build.yaml` est volontairement absent.

## Stockage

- `/data/altserver`: données persistantes upstream
- `/data/altserver/lockdown`: données de jumelage persistantes, liées à `/var/lib/lockdown`
- `/data/altserver/log`: journaux persistants
- `/app/ipa`: partage Home Assistant `share`
- `/data/options.json`: options Supervisor, dont le mot de passe du panneau

## Processus

Le wrapper `ha-entrypoint.sh` prépare les répertoires persistants puis exécute l'entrypoint upstream sans le remplacer. Le panneau Web est ajouté comme programme Supervisor indépendant via `ha-web.conf`.
