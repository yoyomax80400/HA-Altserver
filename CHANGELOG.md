# Changelog

## 0.2.0
- Suppression du build.yaml déprécié.
- Suppression du pull direct de l'image upstream GHCR.
- Build de l'image upstream depuis ses sources dans GitHub Actions, puis publication dans le GHCR du propriétaire du dépôt.
- L'add-on HA consomme une image précompilée via `image:`.
- Conservation de l'entrypoint et de la configuration Supervisor upstream ; ajout du panneau Web comme service Supervisor.
- Persistance des données et du jumelage dans le volume `/data` de l'add-on.
