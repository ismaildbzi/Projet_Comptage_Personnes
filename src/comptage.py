"""Détection, suivi et comptage de personnes au franchissement d'une ligne."""
from pathlib import Path
import csv
import subprocess
import tempfile

import cv2
import numpy as np


class Compteur:
    """Mémorise le dernier côté stable de chaque piste (zone morte en pixels)."""

    def __init__(self, a, b, marge=12, entree_cote=1):
        self.a, self.b = np.asarray(a, float), np.asarray(b, float)
        self.d = self.b - self.a
        self.longueur = float(np.linalg.norm(self.d))
        if self.longueur == 0 or entree_cote not in (-1, 1):
            raise ValueError("Ligne invalide ou sens d'entrée invalide")
        self.marge, self.entree_cote = marge, entree_cote
        self.etats = {}
        self.entrees = self.sorties = 0
        self.evenements = []

    def distance(self, p):
        q = np.asarray(p, float) - self.a
        return float((self.d[0]*q[1] - self.d[1]*q[0]) / self.longueur)

    def actualiser(self, identifiant, p, temps):
        """Compte seulement si le segment de trajectoire coupe la ligne finie."""
        dist = self.distance(p)
        if abs(dist) < self.marge:
            return
        cote = 1 if dist > 0 else -1
        ancien = self.etats.get(identifiant)
        self.etats[identifiant] = (cote, np.asarray(p, float), dist)
        if ancien is None or ancien[0] == cote:
            return
        _, point, d0 = ancien
        intersection = point + (np.asarray(p, float)-point) * (d0 / (d0-dist))
        position = float(np.dot(intersection-self.a, self.d) / self.longueur**2)
        if not 0 <= position <= 1:
            return
        sens = 'entree' if cote == self.entree_cote else 'sortie'
        if sens == 'entree':
            self.entrees += 1
        else:
            self.sorties += 1
        self.evenements.append((round(temps, 3), identifiant, sens))


def traiter(video, dossier, config, progression=print):
    """Produit vidéo H.264, journal par image et liste des franchissements."""
    from ultralytics import YOLO
    import imageio_ffmpeg

    video, dossier = Path(video), Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise OSError(f'Vidéo inaccessible : {video}')
    fps = cap.get(cv2.CAP_PROP_FPS)
    w, h = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    if fps <= 0 or w <= 0 or h <= 0:
        cap.release()
        raise ValueError('Métadonnées vidéo invalides')
    # Sortie limitée à 1920 pixels de large pour faciliter la lecture.
    scale = min(1., 1920/w)
    ow, oh = max(2, int(w*scale)//2*2), max(2, int(h*scale)//2*2)
    a = np.array(config['ligne_debut']) * [w, h]
    b = np.array(config['ligne_fin']) * [w, h]
    compteur = Compteur(a, b, config['marge_px'], config['cote_entree'])
    journal = []
    numero = 0
    try:
        modele = YOLO(config['modele'])
        # Un fichier temporaire évite de conserver une vidéo intermédiaire en cas d'échec.
        with tempfile.TemporaryDirectory(dir=dossier) as tmp:
            brut = Path(tmp) / 'brut.mp4'
            writer = cv2.VideoWriter(str(brut), cv2.VideoWriter_fourcc(*'mp4v'), fps, (ow, oh))
            if not writer.isOpened():
                raise OSError('Impossible de créer la vidéo temporaire')
            try:
                while True:
                    ok, image = cap.read()
                    if not ok:
                        break
                    resultat = modele.track(image, persist=True, tracker='bytetrack.yaml', classes=[0],
                                            conf=config['confiance'], imgsz=config['taille'], verbose=False)[0]
                    temps = numero / fps
                    boites = resultat.boxes
                    if boites is not None and boites.id is not None:
                        for xy, ident in zip(boites.xyxy.cpu().numpy(), boites.id.cpu().numpy().astype(int)):
                            x1, y1, x2, y2 = xy.astype(int)
                            compteur.actualiser(int(ident), ((x1+x2)/2, y2), temps)
                            cv2.rectangle(image, (x1,y1), (x2,y2), (60,220,60), max(2,w//800))
                            cv2.putText(image, f'ID {ident}', (x1,max(30,y1-8)), cv2.FONT_HERSHEY_SIMPLEX,
                                        w/1800, (60,220,60), max(2,w//1000))
                    cv2.line(image, tuple(a.astype(int)), tuple(b.astype(int)), (0,255,255), max(3,w//700))
                    occupation = config['occupation_initiale'] + compteur.entrees - compteur.sorties
                    texte = f'Entrees {compteur.entrees} | Sorties {compteur.sorties} | Occupation {occupation}'
                    cv2.putText(image, texte, (20,max(40,h//25)), cv2.FONT_HERSHEY_SIMPLEX,
                                w/1500, (0,0,0), max(4,w//450))
                    cv2.putText(image, texte, (20,max(40,h//25)), cv2.FONT_HERSHEY_SIMPLEX,
                                w/1500, (255,255,255), max(2,w//1000))
                    writer.write(cv2.resize(image, (ow,oh)) if (ow,oh)!=(w,h) else image)
                    journal.append((numero, round(temps,3), compteur.entrees, compteur.sorties, occupation))
                    numero += 1
                    if numero % max(1,int(fps*30)) == 0:
                        progression(f'{numero/fps:.0f} s traitées')
            finally:
                writer.release()
            if not journal:
                raise ValueError('Aucune image lue')
            sortie = dossier / 'video_comptee.mp4'
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', str(brut),
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                            '-crf', '23', str(sortie)], check=True)
    finally:
        cap.release()
    for nom, entete, lignes in [
        ('occupation.csv', ['image','temps_s','entrees','sorties','occupation'], journal),
        ('evenements.csv', ['temps_s','id','sens'], compteur.evenements),
    ]:
        with (dossier / nom).open('w', newline='', encoding='utf-8') as f:
            ecrivain = csv.writer(f)
            ecrivain.writerow(entete)
            ecrivain.writerows(lignes)
    return {'entrees': compteur.entrees, 'sorties': compteur.sorties, 'video': str(sortie)}
