"""Moteur d'interface graphique Kivy simplifié façon composants HTML/JS."""

import cv2
import numpy as np
from kivy.config import Config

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
from kivy.graphics.texture import Texture
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label

COULEURS = {
    "fond": (0.11, 0.12, 0.15, 1.0),
    "gris": (0.16, 0.18, 0.22, 1.0),
    "bleu": (0.24, 0.55, 0.94, 1.0),
    "vert": (0.20, 0.78, 0.45, 1.0),
    "jaune": (0.95, 0.65, 0.15, 1.0),
    "rouge": (0.92, 0.28, 0.28, 1.0),
    "blanc": (0.95, 0.95, 0.96, 1.0),
    "gris_clair": (0.65, 0.68, 0.74, 1.0),
}


def ligne(*elements, hauteur=0.10):
    return {"type": "ligne", "elements": elements, "hauteur": hauteur}


def texte(contenu, nom=None, couleur="blanc", gras=False, taille="12sp", largeur=1.0, hauteur=0.08):
    return {
        "type": "texte", "contenu": contenu, "nom": nom,
        "couleur": couleur, "gras": gras, "taille": taille,
        "largeur": largeur, "hauteur": hauteur,
    }


def bouton(libelle, nom=None, couleur="bleu", clic=None, largeur=1.0):
    return {"type": "bouton", "libelle": libelle, "nom": nom, "couleur": couleur, "clic": clic, "largeur": largeur}


def zone_video(nom="video", hauteur=0.58):
    return {"type": "video", "nom": nom, "hauteur": hauteur}


class Fenetre:
    """Fenêtre applicative compacte qui masque la complexité de Kivy."""

    def __init__(self, titre, largeur, hauteur, elements, sur_image=None, sur_fermeture=None, fps=30):
        self.titre = titre
        self.largeur = largeur
        self.hauteur = hauteur
        self.elements = elements
        self.sur_image = sur_image
        self.sur_fermeture = sur_fermeture
        self.fps = fps
        self.composants = {}
        self.racine = None

    def _creer_widget(self, desc, dans_ligne=False):
        genre = desc["type"]
        if genre == "ligne":
            boite = BoxLayout(orientation="horizontal", spacing=5, size_hint=(1.0, desc["hauteur"]))
            for elem in desc["elements"]:
                boite.add_widget(self._creer_widget(elem, dans_ligne=True))
            return boite

        size_hint = (desc.get("largeur", 1.0), 1.0) if dans_ligne else (1.0, desc.get("hauteur", 0.1))
        if genre == "texte":
            w = Label(
                text=desc["contenu"], bold=desc["gras"], font_size=desc["taille"],
                color=COULEURS[desc["couleur"]], size_hint=size_hint,
            )
        elif genre == "bouton":
            w = Button(
                text=desc["libelle"], bold=True, font_size="11sp",
                background_color=COULEURS[desc["couleur"]], size_hint=size_hint,
            )
            if desc["clic"] is not None:
                w.bind(on_press=lambda _btn, fn=desc["clic"]: fn())
        elif genre == "video":
            w = Image(fit_mode="contain", size_hint=(1.0, desc["hauteur"]))
        else:
            raise ValueError(f"Composant inconnu : {genre}")

        if desc.get("nom"):
            self.composants[desc["nom"]] = w
        return w

    def construire(self):
        Window.clearcolor = COULEURS["fond"]
        Window.size = (self.largeur, self.hauteur)
        Window.left = 20
        Window.top = max(40, getattr(self, "hauteur_ecran", 1080) - self.hauteur - 60)
        Window.always_on_top = True

        self.racine = BoxLayout(orientation="vertical", spacing=5, padding=6)
        for elem in self.elements:
            self.racine.add_widget(self._creer_widget(elem))
        return self.racine

    def placer_en_bas_a_gauche(self, hauteur_ecran):
        Window.top = max(40, hauteur_ecran - self.hauteur - 60)

    def definir_epingle(self, epingle):
        Window.always_on_top = epingle

    def modifier(self, nom, texte_valeur=None, couleur=None, couleur_fond=None):
        widget = self.composants.get(nom)
        if widget is None:
            return
        if texte_valeur is not None:
            widget.text = texte_valeur
        if couleur is not None:
            widget.color = COULEURS[couleur]
        if couleur_fond is not None:
            widget.background_color = COULEURS[couleur_fond]

    def afficher_image(self, nom, image_bgr):
        widget = self.composants.get(nom)
        if widget is None or image_bgr is None:
            return
        h, w = image_bgr.shape[:2]
        tex = Texture.create(size=(w, h), colorfmt="bgr")
        tex.blit_buffer(cv2.flip(image_bgr, 0).tobytes(), colorfmt="bgr", bufferfmt="ubyte")
        widget.texture = tex

    def afficher_ecran_noir(self, nom_video, nom_statut=None, message=None):
        fond = np.full((480, 640, 3), 35, dtype=np.uint8)
        self.afficher_image(nom_video, fond)
        if nom_statut and message is not None:
            self.modifier(nom_statut, texte_valeur=message)

    def lancer(self):
        fenetre_ref = self

        class _AppKivy(App):
            def build(self):
                self.title = fenetre_ref.titre
                racine = fenetre_ref.construire()
                if fenetre_ref.sur_image is not None:
                    Clock.schedule_interval(lambda _dt: fenetre_ref.sur_image(), 1.0 / fenetre_ref.fps)
                return racine

            def on_stop(self):
                if fenetre_ref.sur_fermeture is not None:
                    fenetre_ref.sur_fermeture()

        _AppKivy().run()
