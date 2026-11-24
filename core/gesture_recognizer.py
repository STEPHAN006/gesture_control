"""
Module de reconnaissance des gestes de la main.
Associe la géométrie des 21 repères et le statut des doigts levés à un geste précis.
Chaque condition est simple, lisible et facile à reproduire manuellement.
"""

import config
from utils.helpers import calculate_distance_2d
from core.finger_counter import count_raised_fingers


def is_pinch_gesture(landmarks, threshold=config.PINCH_CLICK_THRESHOLD):
    """
    Vérifie si le pouce et l'index sont en contact (pincement).
    Utilise la distance euclidienne normalisée entre les deux extrémités.
    
    :param landmarks: Liste des 21 repères de la main
    :param threshold: Seuil de distance normalisée (0.05 par défaut)
    :return: True si pincement détecté, False sinon
    """
    bout_pouce = (landmarks[config.THUMB_TIP]["norm_x"], landmarks[config.THUMB_TIP]["norm_y"])
    bout_index = (landmarks[config.INDEX_TIP]["norm_x"], landmarks[config.INDEX_TIP]["norm_y"])

    distance = calculate_distance_2d(bout_pouce, bout_index)
    return distance < threshold


def recognize_gesture(landmarks):
    """
    Identifie le geste effectué par la main à partir de ses 21 repères.
    
    Ordre de priorité des vérifications :
    1. Poing fermé (0 doigt) -> PAUSE
    2. Pincement (distance pouce-index très faible) -> CLIC
    3. Index seul levé -> DÉPLACEMENT SOURIS
    4. Deux doigts levés (index + majeur) -> SCROLL
    5. Trois doigts levés -> VOLUME
    6. Paume ouverte (5 doigts) -> ACTIVATION
    
    :param landmarks: Liste des 21 repères d'une main
    :return: Nom du geste (chaîne de caractères issue de config)
    """
    if len(landmarks) < 21:
        return config.GESTURE_NONE

    nombre_doigts, statut = count_raised_fingers(landmarks)
    pouce, index, majeur, annulaire, auriculaire = statut

    # 1. Poing fermé : aucun doigt levé
    if nombre_doigts == 0:
        return config.GESTURE_FIST

    # 2. Pincement pouce + index : action de clic prioritaire
    if is_pinch_gesture(landmarks):
        return config.GESTURE_PINCH

    # 3. Index pointé : seul l'index est levé
    if index and not majeur and not annulaire and not auriculaire:
        return config.GESTURE_INDEX_POINTING

    # 4. Deux doigts levés : index et majeur
    if index and majeur and not annulaire and not auriculaire:
        return config.GESTURE_TWO_FINGERS

    # 5. Trois doigts levés
    if nombre_doigts == 3:
        return config.GESTURE_THREE_FINGERS

    # 6. Paume ouverte : les 5 doigts (ou au moins 4 avec la main bien déployée)
    if nombre_doigts >= 4:
        return config.GESTURE_PALM_OPEN

    return config.GESTURE_NONE
