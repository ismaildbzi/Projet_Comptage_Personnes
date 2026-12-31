# Comptage de personnes

Mini-projet de vision par ordinateur — Ismail DABOUZI.

Le programme utilise YOLO et ByteTrack pour suivre les personnes, compter les entrées et sorties et afficher l’occupation.

## Lancer le projet

Dans PowerShell, ouvrir le dossier du projet puis lancer

```powershell
& .\ouvrir_jupyter.ps1
```

Si les dépendances ne sont pas installées dans le venv utilisé, les installer avec

```powershell
& "$env:USERPROFILE\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

Ouvrir `Comptage.ipynb` dans Jupyter et exécuter les cellules dans l’ordre.

## Choisir une vidéo

Placer les vidéos MP4 dans `donnees/videos/`. Dans le notebook, modifier le nom de `VIDEO`. Régler la ligne et le sens dans `config.json` ou `config_caviar.json` pour les scènes CAVIAR. Vérifier l’occupation initiale.

## Résultats

Les vidéos annotées, les CSV et les courbes sont dans `resultats/<nom_video>/`.

Les vidéos CAVIAR proviennent du [projet CAVIAR](https://groups.inf.ed.ac.uk/vision/DATASETS/CAVIAR/CAVIARDATA1/), sous licence CC BY-SA. Les annotations originales sont dans `donnees/CAVIAR/`. Les comptes automatiques doivent être vérifiés manuellement.

