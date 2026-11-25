"""
Module de reconnaissance des gestes de la main.
Associe la géométrie des 21 repères et le statut des doigts levés à un geste précis.
Intègre le nouveau geste de clic : Index pointé + Auriculaire pointé (les cornes).
"""

import config
from utils.helpers import calculate_distance_2d
from core.finger_counter import count_raised_fingers


def is_rock_click_gesture(statut_doigts):
    """
    Détermine si le geste de clic 'Index + Auriculaire' est actif.
    L'index et le petit doigt sont pointés, le majeur et l'annulaire sont repliés.
    
    :param statut_doigts: Liste de 5 booléens [pouce, index, majeur, annulaire, auriculaire]
    :return: True si clic détecté, False sinon
    """
    pouce, index, majeur, annulaire, auriculaire = statut_doigts
    return index and auriculaire and not majeur and not annulaire


def is_pinch_gesture(landmarks, threshold=config.PINCH_CLICK_THRESHOLD):
    """
    Vérifie si le pouce et l'index sont en contact (pincement alternatif).
    
    :param landmarks: Liste des 21 repères de la main
    :param threshold: Seuil de distance normalisée
    :return: True si pincement détecté, False sinon
    """
    bout_pouce = (landmarks[config.THUMB_TIP]["norm_x"], landmarks[config.THUMB_TIP]["norm_y"])
    bout_index = (landmarks[config.INDEX_TIP]["norm_x"], landmarks[config.INDEX_TIP]["norm_y"])

    distance = calculate_distance_2d(bout_pouce, bout_index)
    return distance < threshold


def recognize_gesture(landmarks):
    """
    Identifie le geste effectué par la main à partir de ses 21 repères.
    
    Ordre d'évaluation :
    1. Poing fermé (0 doigt) -> PAUSE
    2. Index + Auriculaire levés -> CLIC GAUCHE
    3. Pincement pouce + index -> CLIC ALTERNATIF
    4. Index seul levé -> DÉPLACEMENT SOURIS
    5. Deux doigts levés (index + majeur) -> SCROLL
    6. Trois doigts levés -> VOLUME
    7. Paume ouverte (>= 4 doigts) -> ACTIVATION
    
    :param landmarks: Liste des 21 repères d'une main
    :return: Nom du geste reconnu
    """
    if len(landmarks) < 21:
        return config.GESTURE_NONE

    nombre_doigts, statut = count_raised_fingers(landmarks)
    pouce, index, majeur, annulaire, auriculaire = statut

    # 1. Poing fermé : pause
    if nombre_doigts == 0:
        return config.GESTURE_FIST

    # 2. Clic gauche : Index + Auriculaire levés
    if is_rock_click_gesture(statut):
        return config.GESTURE_CLICK_INDEX_PINKY

    # 3. Pincement alternatif
    if is_pinch_gesture(landmarks):
        return config.GESTURE_PINCH

    # 4. Index seul pointé : déplacement souris
    if index and not majeur and not annulaire and not auriculaire:
        return config.GESTURE_INDEX_POINTING

    # 5. Deux doigts levés : scroll
    if index and majeur and not annulaire and not auriculaire:
        return config.GESTURE_TWO_FINGERS

    # 6. Trois doigts levés : volume
    if nombre_doigts == 3:
        return config.GESTURE_THREE_FINGERS

    # 7. Paume ouverte : activation
    if nombre_doigts >= 4:
        return config.GESTURE_PALM_OPEN

    return config.GESTURE_NONE
