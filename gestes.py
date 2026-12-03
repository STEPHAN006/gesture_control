"""Fonctions OpenCV (caméra et dessin) et reconnaissance des gestes."""

import cv2
from dependance.pilote_souris import convertir_echelle, distance

NOMS_DOIGTS = ("pouce", "index", "majeur", "annulaire", "auriculaire")


# --- Caméra et dessin OpenCV ---

def ouvrir_camera():
    """Ouvre la webcam principale en 640x480."""
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        return None
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return camera


def lire_image(camera):
    """Lit une image webcam et applique l'effet miroir horizontal."""
    if camera is None or not camera.isOpened():
        return None
    reussite, image = camera.read()
    if not reussite or image is None:
        return None
    return cv2.flip(image, 1)


def fermer_camera(camera):
    """Libère la webcam proprement."""
    if camera is not None:
        camera.release()


def dessiner_jauge(image, point_1, point_2, texte, couleur):
    """Trace une ligne et un texte sur l'image OpenCV pour le mode 2 mains."""
    cv2.line(image, point_1, point_2, couleur, 2)
    cv2.circle(image, point_1, 6, couleur, -1)
    cv2.circle(image, point_2, 6, couleur, -1)
    pos_x = max(10, min(point_1[0], point_2[0]))
    pos_y = max(20, min(point_1[1], point_2[1]) - 10)
    cv2.putText(image, texte, (pos_x, pos_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, couleur, 2)


# --- Analyse des doigts et gestes ---

def doigt_est_leve(main, nom_doigt):
    """Indique si un doigt est levé (True) ou plié (False)."""
    if nom_doigt == "pouce":
        x_bout, y_bout, _ = main.bout("pouce")
        x_art, y_art, _ = main.articulation("pouce")
        x_base, y_base, _ = main.base("auriculaire")
        return distance((x_bout, y_bout), (x_base, y_base)) > distance((x_art, y_art), (x_base, y_base))

    _, _, y_bout = main.bout(nom_doigt)
    _, _, y_art = main.articulation(nom_doigt)
    return y_bout < y_art


def compter_doigts(main):
    """Retourne (nombre_total, dictionnaire_par_doigt)."""
    etat = {}
    total = 0
    for nom in NOMS_DOIGTS:
        leve = doigt_est_leve(main, nom)
        etat[nom] = leve
        if leve:
            total = total + 1
    return total, etat


def est_clic_rock(etat):
    """Index + Auriculaire levés, Majeur et Annulaire pliés."""
    return etat["index"] and etat["auriculaire"] and not etat["majeur"] and not etat["annulaire"]


def est_pincement(main):
    """Pouce et Index très proches."""
    return distance(main.position("pouce"), main.position("index")) < 0.05


def reconnaitre_geste(main):
    """Associe la position des doigts à un nom de geste simple."""
    total, etat = compter_doigts(main)

    if total == 0:
        return "Poing fermé (Pause)"
    if est_clic_rock(etat):
        return "Index + Auriculaire (Clic gauche)"
    if est_pincement(main):
        return "Pincement (Clic alternatif)"
    if etat["index"] and not etat["majeur"] and not etat["annulaire"] and not etat["auriculaire"]:
        return "Index pointé (Souris)"
    if etat["index"] and etat["majeur"] and not etat["annulaire"] and not etat["auriculaire"]:
        return "Deux doigts (Défilement)"
    if total == 3:
        return "Trois doigts (Volume 1 main)"
    if total >= 4:
        return "Paume ouverte (Activer)"
    return "Aucun"


def calculer_volume_main(main):
    """Calcule un volume (0..100%) depuis l'écart pouce-index."""
    ecart = distance(main.position("pouce"), main.position("index"))
    return int(convertir_echelle(ecart, 0.04, 0.22, 0, 100))


def calculer_volume_deux_mains(ecart_horizontal):
    return int(convertir_echelle(ecart_horizontal, 0.08, 0.55, 0, 100))


def calculer_luminosite_deux_mains(ecart_vertical):
    return int(convertir_echelle(ecart_vertical, 0.05, 0.45, 10, 100))
