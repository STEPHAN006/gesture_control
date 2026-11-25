"""
VisionControl - Application principale de contrôle PC par gestes de la main.
Conçue en format incrustation compact (Picture-in-Picture) en bas à gauche de l'écran.

Contrôles ergonomiques :
1. Déplacement souris : Index pointé seul.
2. Clic gauche : Index + Auriculaire pointés (arrêt du curseur et clic immédiat sur cible).
3. Défilement : Deux doigts (Index + Majeur).
4. Contrôle à deux mains avec exclusion mutuelle stricte :
   - Index sur la même hauteur (horizontal) : Mode Volume exclusif (la luminosité ne change pas).
   - Index espacés en hauteur (vertical) : Mode Luminosité exclusif (le volume ne change pas).
   - Verrouillage du premier geste engagé (pas de changement simultané).
"""

import cv2
from kivy.config import Config

# Configuration de la fenêtre compacte (PiP) et placement par défaut
Config.set("graphics", "width", "440")
Config.set("graphics", "height", "360")
Config.set("graphics", "resizable", "1")
Config.set("graphics", "position", "custom")
Config.set("graphics", "left", "20")
Config.set("graphics", "top", "660")
Config.set("graphics", "always_on_top", "1")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window

import config
from core.camera import CameraManager
from core.hand_detector import HandDetector
from core.finger_counter import count_raised_fingers
from core.gesture_recognizer import recognize_gesture, is_rock_click_gesture
from core.gesture_stabilizer import GestureStabilizer
from core.mouse_controller import MouseController
from core.scroll_controller import ScrollController
from core.volume_controller import VolumeController
from core.brightness_controller import BrightnessController
from ui.dashboard import Dashboard


class VisionControlApp(App):
    """Application principale orchestrant la vision par ordinateur et l'interface."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title = "VisionControl"

        # Initialisation du noyau
        self.camera = CameraManager()
        self.detector = HandDetector()
        self.stabilizer = GestureStabilizer()
        self.mouse = MouseController()
        self.scroll = ScrollController()
        self.volume = VolumeController()
        self.brightness = BrightnessController()

        # États internes
        self.is_camera_running = False
        self.control_mode = config.STATE_DISABLED
        self.is_pinned = True

        # Mode exclusif à deux mains : None, "VOLUME", ou "LUMINOSITE"
        # Empêche tout changement simultané involontaire
        self.two_hands_mode = None

    def build(self):
        """Construit l'interface et configure la position en bas à gauche."""
        Window.clearcolor = config.COLOR_BACKGROUND

        hauteur_ecran = self.mouse.screen_height
        largeur_fenetre = 440
        hauteur_fenetre = 360

        Window.size = (largeur_fenetre, hauteur_fenetre)
        Window.left = 20
        Window.top = max(40, hauteur_ecran - hauteur_fenetre - 60)
        Window.always_on_top = self.is_pinned

        callbacks = {
            "toggle_camera": self.on_toggle_camera,
            "toggle_control": self.on_toggle_control,
            "emergency_stop": self.on_emergency_stop,
            "toggle_pin": self.on_toggle_pin
        }

        self.dashboard = Dashboard(callbacks=callbacks)

        # Boucle temps réel à 30 FPS
        Clock.schedule_interval(self.process_frame_loop, 1.0 / config.CAMERA_FPS)

        return self.dashboard

    def on_toggle_pin(self, instance=None):
        """Active ou désactive la fenêtre toujours au premier plan."""
        self.is_pinned = not self.is_pinned
        Window.always_on_top = self.is_pinned
        if self.is_pinned:
            self.dashboard.btn_pin.text = "Épinglé"
            self.dashboard.btn_pin.background_color = config.COLOR_PRIMARY
        else:
            self.dashboard.btn_pin.text = "Flottant"
            self.dashboard.btn_pin.background_color = config.COLOR_SURFACE

    def on_toggle_camera(self, instance=None):
        """Démarre ou arrête la caméra vidéo."""
        if not self.is_camera_running:
            reussite = self.camera.start()
            if reussite:
                self.is_camera_running = True
                self.dashboard.btn_camera.text = "Arrêter"
                self.dashboard.btn_camera.background_color = config.COLOR_WARNING
            else:
                erreur = self.camera.get_last_error()
                self.dashboard.camera_widget.show_placeholder(erreur)
        else:
            self.camera.stop()
            self.is_camera_running = False
            self.dashboard.btn_camera.text = "Caméra"
            self.dashboard.btn_camera.background_color = config.COLOR_PRIMARY
            self.dashboard.camera_widget.show_placeholder("Caméra arrêtée")
            self.on_emergency_stop()

    def on_toggle_control(self, instance=None):
        """Active ou désactive le contrôle effectif du PC."""
        if self.control_mode == config.STATE_ACTIVE:
            self.control_mode = config.STATE_DISABLED
            self.mouse.set_active(False)
            self.scroll.set_active(False)
            self.dashboard.btn_control.text = "Activer"
            self.dashboard.btn_control.background_color = config.COLOR_SURFACE
        else:
            self.control_mode = config.STATE_ACTIVE
            self.mouse.set_active(True)
            self.scroll.set_active(True)
            self.dashboard.btn_control.text = "Désactiver"
            self.dashboard.btn_control.background_color = config.COLOR_SUCCESS

    def on_emergency_stop(self, instance=None):
        """Arrêt d'urgence immédiat : bloque tout contrôle de la machine."""
        self.control_mode = config.STATE_DISABLED
        self.mouse.set_active(False)
        self.scroll.set_active(False)
        self.mouse.reset()
        self.scroll.reset()
        self.stabilizer.reset()
        self.two_hands_mode = None
        self.dashboard.btn_control.text = "Activer"
        self.dashboard.btn_control.background_color = config.COLOR_SURFACE

    def process_frame_loop(self, dt):
        """Boucle principale de traitement vidéo et exécution des actions."""
        if not self.is_camera_running:
            return

        success, frame = self.camera.read_frame()
        if not success or frame is None:
            return

        # 1. Détection des mains et squelette
        annotated_frame = self.detector.find_hands(frame, draw=True)
        hands_count = self.detector.get_hands_count()

        if hands_count >= 2:
            # Mode à deux mains exclusif (Volume OU Luminosité selon l'axe dominant initial)
            action_text, gesture_name = self._process_two_hands(annotated_frame, frame.shape)
            fingers_count = 2
            stable_gesture = gesture_name
        elif hands_count == 1:
            # Réinitialisation du verrouillage à deux mains
            self.two_hands_mode = None

            # Mode à une main : Souris (Index), Clic (Index + Auriculaire), Scroll (2 doigts)
            landmarks = self.detector.get_landmarks(frame.shape, hand_index=0)
            fingers_count, statut_doigts = count_raised_fingers(landmarks)
            raw_gesture = recognize_gesture(landmarks)
            stable_gesture = self.stabilizer.update(raw_gesture)

            action_text = self._process_single_hand(raw_gesture, stable_gesture, statut_doigts, landmarks)
        else:
            # Aucune main visible
            self.two_hands_mode = None
            fingers_count = 0
            stable_gesture = config.GESTURE_NONE
            action_text = "Aucune main détectée"
            self.stabilizer.reset()
            self.mouse.reset()
            self.scroll.reset()

        # 2. Rafraîchissement graphique
        self.dashboard.camera_widget.update_frame(annotated_frame)
        self.dashboard.update_status(
            mode=self.control_mode,
            hands_count=hands_count,
            fingers_count=fingers_count,
            gesture=stable_gesture,
            action_text=action_text
        )

    def _process_two_hands(self, frame, frame_shape):
        """
        Gère le contrôle exclusif à deux mains :
        - Si les index sont sur la même hauteur (axe horizontal dominant) : contrôle UNIQUEMENT le Volume.
        - Si les index sont espacés en hauteur (axe vertical dominant) : contrôle UNIQUEMENT la Luminosité.
        Verrouille le mode choisi tant que les deux mains restent visibles.
        """
        landmarks0 = self.detector.get_landmarks(frame_shape, hand_index=0)
        landmarks1 = self.detector.get_landmarks(frame_shape, hand_index=1)

        if len(landmarks0) < 21 or len(landmarks1) < 21:
            return "Deux mains détectées", "Deux mains"

        idx0 = landmarks0[config.INDEX_TIP]
        idx1 = landmarks1[config.INDEX_TIP]

        delta_x = abs(idx0["norm_x"] - idx1["norm_x"])
        delta_y = abs(idx0["norm_y"] - idx1["norm_y"])

        pt1 = (idx0["x"], idx0["y"])
        pt2 = (idx1["x"], idx1["y"])

        # 1. Sélection et verrouillage du mode lors de la première détection
        if self.two_hands_mode is None:
            # Si le décalage vertical est supérieur à l'écart horizontal -> Luminosité
            if delta_y > delta_x:
                self.two_hands_mode = "LUMINOSITE"
            else:
                # Sinon (même hauteur ou écart horizontal plus grand) -> Volume
                self.two_hands_mode = "VOLUME"

        # 2. Exécution du mode exclusif verrouillé
        if self.two_hands_mode == "VOLUME":
            vol_pct = self.volume.calculate_volume_from_delta_x(delta_x)
            if self.control_mode == config.STATE_ACTIVE:
                self.volume.set_system_volume(vol_pct)

            action_text = f"VOLUME (Axe X) : {vol_pct}% [Luminosité figée]"
            gesture_name = f"Volume 2 mains ({vol_pct}%)"

            # Tracé d'un repère horizontal bleu/cyan
            cv2.line(frame, pt1, (pt2[0], pt1[1]), (255, 180, 0), 2)
            cv2.circle(frame, pt1, 6, (255, 180, 0), -1)
            cv2.circle(frame, pt2, 6, (255, 180, 0), -1)
            cv2.putText(frame, f"VOLUME X: {vol_pct}%", (min(pt1[0], pt2[0]), max(20, min(pt1[1], pt2[1]) - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 180, 0), 2)

        else: # self.two_hands_mode == "LUMINOSITE"
            lum_pct = self.brightness.calculate_brightness_from_delta(delta_y)
            if self.control_mode == config.STATE_ACTIVE:
                self.brightness.set_system_brightness(lum_pct)

            action_text = f"LUMINOSITÉ (Axe Y) : {lum_pct}% [Volume figé]"
            gesture_name = f"Luminosité 2 mains ({lum_pct}%)"

            # Tracé d'un repère vertical jaune
            cv2.line(frame, pt1, (pt1[0], pt2[1]), (0, 255, 255), 2)
            cv2.circle(frame, pt1, 6, (0, 255, 255), -1)
            cv2.circle(frame, pt2, 6, (0, 255, 255), -1)
            cv2.putText(frame, f"LUM Y: {lum_pct}%", (max(10, min(pt1[0], pt2[0])), max(20, min(pt1[1], pt2[1]) - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

        return action_text, gesture_name

    def _process_single_hand(self, raw_gesture, stable_gesture, statut_doigts, landmarks):
        """Gère les actions à une main : Souris, Clic Index+Auriculaire, Scroll."""
        # Transitions d'état (Activation / Pause)
        if stable_gesture == config.GESTURE_PALM_OPEN and self.control_mode == config.STATE_PAUSED:
            self.control_mode = config.STATE_ACTIVE
            self.mouse.set_active(True)
            self.scroll.set_active(True)
            return "Contrôle réactivé"

        if stable_gesture == config.GESTURE_FIST and self.control_mode == config.STATE_ACTIVE:
            self.control_mode = config.STATE_PAUSED
            self.mouse.set_active(False)
            self.scroll.set_active(False)
            return "Contrôle en pause"

        if self.control_mode != config.STATE_ACTIVE:
            return f"Mode {self.control_mode}"

        # 1. Clic gauche : Index + Auriculaire levés
        # Le curseur s'arrête exactement à sa position actuelle et effectue un clic gauche
        if is_rock_click_gesture(statut_doigts):
            clic_fait = self.mouse.click()
            if clic_fait:
                return "CLIC GAUCHE EFFECTUÉ !"
            return "Index + Auriculaire (maintien)"

        # 2. Déplacement du curseur : Index seul pointé
        pouce, index, majeur, annulaire, auriculaire = statut_doigts
        if index and not majeur and not annulaire and not auriculaire:
            norm_x = landmarks[config.INDEX_TIP]["norm_x"]
            norm_y = landmarks[config.INDEX_TIP]["norm_y"]
            px, py = self.mouse.move_to(norm_x, norm_y)
            return f"Curseur ({px}, {py})"

        # 3. Défilement : Deux doigts (Index + Majeur)
        if index and majeur and not annulaire and not auriculaire:
            norm_y = landmarks[config.INDEX_TIP]["norm_y"]
            scroll_amt = self.scroll.process_movement(norm_y)
            if scroll_amt != 0:
                return f"Défilement : {scroll_amt:+d}"
            return "Défilement prêt"

        # 4. Trois doigts levés : Volume 1 main
        if stable_gesture == config.GESTURE_THREE_FINGERS:
            vol = self.volume.calculate_volume_from_landmarks(landmarks)
            self.volume.set_system_volume(vol)
            return f"Volume 1 main : {vol}%"

        self.mouse.reset()
        self.scroll.reset()
        return "Geste neutre"

    def on_stop(self):
        """Libère toutes les ressources lors de la fermeture."""
        self.camera.stop()
        self.detector.close()
        self.mouse.close()
        self.scroll.close()


if __name__ == "__main__":
    VisionControlApp().run()
