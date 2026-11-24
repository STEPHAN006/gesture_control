"""
Module d'analyse et de comptage des doigts levés.
Fournit une fonction claire et géométrique compréhensible par les étudiants.
Distingue le cas particulier du pouce (mouvement latéral) des quatre autres doigts (mouvement vertical).
"""

import config
from utils.helpers import calculate_distance_2d


def is_finger_raised(landmarks, tip_id, pip_id):
    """
    Détermine si un des quatre doigts verticaux (Index, Majeur, Annulaire, Auriculaire) est levé.
    Dans le repère image OpenCV, l'axe Y est orienté vers le bas (0 en haut, max en bas).
    Un doigt levé a donc une extrémité (TIP) située plus haut (coordonnée Y plus petite)
    que sa première articulation intermédiaire (PIP).
    
    :param landmarks: Liste des 21 repères de la main
    :param tip_id: Index de l'extrémité du doigt
    :param pip_id: Index de l'articulation intermédiaire
    :return: True si le doigt est levé, False s'il est plié
    """
    coordonnee_y_bout = landmarks[tip_id]["y"]
    coordonnee_y_articulation = landmarks[pip_id]["y"]
    
    # Plus haut dans l'image = coordonnée Y plus faible
    return coordonnee_y_bout < coordonnee_y_articulation


def is_thumb_raised(landmarks):
    """
    Détermine si le pouce est écarté/levé.
    
    EXPLICATION PÉDAGOGIQUE POUR LES ÉTUDIANTS :
    Contrairement aux quatre autres doigts qui se plient et s'étirent verticalement,
    le pouce possède une anatomie opposable avec un mouvement principalement latéral.
    Une comparaison sur l'axe Y ne fonctionne pas de façon fiable.
    
    On compare ici la distance entre le bout du pouce (THUMB_TIP, index 4) et la base du
    petit doigt (PINKY_MCP, index 17). Quand le pouce est écarté (ouvert), la distance est
    nettement supérieure à celle mesurée lorsque le pouce est replié contre la paume.
    
    :param landmarks: Liste des 21 repères de la main
    :return: True si le pouce est levé/écarté, False sinon
    """
    bout_pouce = (landmarks[config.THUMB_TIP]["norm_x"], landmarks[config.THUMB_TIP]["norm_y"])
    articulation_pouce = (landmarks[config.THUMB_IP]["norm_x"], landmarks[config.THUMB_IP]["norm_y"])
    base_auriculaire = (landmarks[config.PINKY_MCP]["norm_x"], landmarks[config.PINKY_MCP]["norm_y"])

    distance_bout = calculate_distance_2d(bout_pouce, base_auriculaire)
    distance_articulation = calculate_distance_2d(articulation_pouce, base_auriculaire)

    # Si le bout est plus éloigné de la base du petit doigt que l'articulation IP, le pouce est écarté
    return distance_bout > distance_articulation


def count_raised_fingers(landmarks):
    """
    Compte les doigts levés et retourne le statut détaillé pour chacun.
    
    :param landmarks: Liste des 21 repères d'une main détectée
    :return: Tuple (total_doigts: int, statut_doigts: list[bool])
             statut_doigts = [pouce, index, majeur, annulaire, auriculaire]
    """
    if len(landmarks) < 21:
        return 0, [False, False, False, False, False]

    # Analyse du pouce (latéral)
    pouce_leve = is_thumb_raised(landmarks)

    # Analyse des quatre autres doigts (vertical)
    index_leve = is_finger_raised(landmarks, config.INDEX_TIP, config.INDEX_PIP)
    majeur_leve = is_finger_raised(landmarks, config.MIDDLE_TIP, config.MIDDLE_PIP)
    annulaire_leve = is_finger_raised(landmarks, config.RING_TIP, config.RING_PIP)
    auriculaire_leve = is_finger_raised(landmarks, config.PINKY_TIP, config.PINKY_PIP)

    statut_doigts = [pouce_leve, index_leve, majeur_leve, annulaire_leve, auriculaire_leve]
    total_doigts = sum(1 for doigt in statut_doigts if doigt)

    return total_doigts, statut_doigts
