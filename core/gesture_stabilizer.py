"""
Module de stabilisation temporelle des gestes.
Empêche les déclenchements intempestifs et les micro-saccades en exigeant
qu'un geste soit détecté sur plusieurs images consécutives avant validation.
"""

import config


class GestureStabilizer:
    """Filtre anti-rebond temporel pour les gestes reconnus."""

    def __init__(self, required_frames=config.STABILIZATION_FRAMES):
        """
        Initialise le stabilisateur.
        
        :param required_frames: Nombre d'images consécutives nécessaires
        """
        self.required_frames = required_frames
        self.candidate_gesture = config.GESTURE_NONE
        self.candidate_count = 0
        self.current_stable_gesture = config.GESTURE_NONE

    def update(self, raw_gesture):
        """
        Met à jour l'historique avec le geste instantané détecté dans la dernière image.
        
        :param raw_gesture: Geste brut détecté instantanément
        :return: Geste stable validé
        """
        # Si le même geste continue d'être observé
        if raw_gesture == self.candidate_gesture:
            self.candidate_count += 1
        else:
            # Nouveau geste candidat : on réinitialise le compteur
            self.candidate_gesture = raw_gesture
            self.candidate_count = 1

        # Si le candidat persiste assez longtemps, il devient le geste officiel
        if self.candidate_count >= self.required_frames:
            self.current_stable_gesture = self.candidate_gesture

        return self.current_stable_gesture

    def get_current_gesture(self):
        """Retourne le geste actuellement validé et stable."""
        return self.current_stable_gesture

    def reset(self):
        """Réinitialise l'état du stabilisateur."""
        self.candidate_gesture = config.GESTURE_NONE
        self.candidate_count = 0
        self.current_stable_gesture = config.GESTURE_NONE
