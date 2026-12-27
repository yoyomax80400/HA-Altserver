# Changelog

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
