"""
Module utilitaire contenant des fonctions mathématiques et géométriques pures.
Toutes les fonctions sont simples, directes et documentées pour les étudiants.
"""

import math


def calculate_distance_2d(point_a, point_b):
    """
    Calcule la distance euclidienne entre deux points 2D.
    Formule: racine_carree((x2 - x1)^2 + (y2 - y1)^2)
    
    :param point_a: Tuple ou liste (x1, y1)
    :param point_b: Tuple ou liste (x2, y2)
    :return: Distance euclidienne flottante
    """
    delta_x = point_b[0] - point_a[0]
    delta_y = point_b[1] - point_a[1]
    
    somme_des_carres = (delta_x ** 2) + (delta_y ** 2)
    return math.sqrt(somme_des_carres)


def clamp(valeur, minimum, maximum):
    """
    Restreint une valeur dans un intervalle fermé [minimum, maximum].
    
    :param valeur: Valeur numérique d'entrée
    :param minimum: Borne inférieure
    :param maximum: Borne supérieure
    :return: Valeur bornée
    """
    if valeur < minimum:
        return minimum
    if valeur > maximum:
        return maximum
    return valeur


def map_range(valeur, in_min, in_max, out_min, out_max):
    """
    Convertit linéairement une valeur d'une plage d'entrée vers une plage de sortie.
    La valeur résultante est automatiquement bornée dans [out_min, out_max].
    
    :param valeur: Valeur à convertir
    :param in_min: Début de l'intervalle de départ
    :param in_max: Fin de l'intervalle de départ
    :param out_min: Début de l'intervalle d'arrivée
    :param out_max: Fin de l'intervalle d'arrivée
    :return: Valeur convertie et bornée
    """
    # Éviter la division par zéro si la plage d'entrée est nulle
    if in_max == in_min:
        return out_min
    
    # Calcul du ratio normalisé entre 0.0 et 1.0
    ratio = (valeur - in_min) / (in_max - in_min)
    ratio = clamp(ratio, 0.0, 1.0)
    
    # Projection sur l'intervalle de sortie
    resultat = out_min + ratio * (out_max - out_min)
    return resultat


def calculate_moving_average(points_list):
    """
    Calcule la moyenne arithmétique d'une liste de points (x, y).
    Utilisé pour lisser les coordonnées du curseur et éviter les tremblements.
    
    :param points_list: Liste de tuples [(x1, y1), (x2, y2), ...]
    :return: Tuple (moyenne_x, moyenne_y)
    """
    nombre_de_points = len(points_list)
    if nombre_de_points == 0:
        return (0.0, 0.0)
    
    somme_x = sum(p[0] for p in points_list)
    somme_y = sum(p[1] for p in points_list)
    
    moyenne_x = somme_x / nombre_de_points
    moyenne_y = somme_y / nombre_de_points
    return (moyenne_x, moyenne_y)
