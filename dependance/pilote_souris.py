"""Pilotes bas niveau : souris absolue (Wayland uinput / X11), molette, volume et luminosité."""

from collections import deque
from pathlib import Path
import math
import shutil
import subprocess
import time
import pyautogui

try:
    from evdev import AbsInfo, UInput, ecodes as e
    HAS_UINPUT = True
except ImportError:
    AbsInfo = UInput = e = None
    HAS_UINPUT = False


def borner(valeur, minimum, maximum):
    return max(minimum, min(maximum, valeur))


def convertir_echelle(valeur, entree_min, entree_max, sortie_min, sortie_max):
    if entree_max == entree_min:
        return sortie_min
    ratio = borner((valeur - entree_min) / (entree_max - entree_min), 0.0, 1.0)
    return sortie_min + ratio * (sortie_max - sortie_min)


def distance(point_a, point_b):
    return math.hypot(point_b[0] - point_a[0], point_b[1] - point_a[1])


class Souris:
    """Contrôle le curseur (uinput absolu sous Wayland, repli PyAutoGUI sous X11)."""

    def __init__(self, marge=0.15, lissage=5, zone_morte_px=2, delai_clic=0.35):
        xauth = Path.home() / ".Xauthority"
        if not xauth.exists():
            try:
                xauth.touch()
            except OSError:
                pass

        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.001
        taille = pyautogui.size()
        self.largeur_ecran = taille.width
        self.hauteur_ecran = taille.height

        self.marge = marge
        self.zone_morte_px = zone_morte_px
        self.delai_clic = delai_clic
        self.historique = deque(maxlen=lissage)
        self.actif = False
        self.dernier_clic = 0.0
        self.pos_x = None
        self.pos_y = None
        self.uinput = self._creer_uinput()

    def _creer_uinput(self):
        if not HAS_UINPUT:
            return None
        try:
            capacites = {
                e.EV_ABS: [
                    (e.ABS_X, AbsInfo(0, 0, max(1, self.largeur_ecran - 1), 0, 0, 0)),
                    (e.ABS_Y, AbsInfo(0, 0, max(1, self.hauteur_ecran - 1), 0, 0, 0)),
                ],
                e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE],
            }
            return UInput(capacites, name="visioncontrol-virtual-mouse")
        except Exception:
            return None

    def definir_actif(self, actif):
        self.actif = actif
        if not actif:
            self.reinitialiser()

    def _vers_ecran(self, norm_x, norm_y):
        bas, haut = self.marge, 1.0 - self.marge
        x = convertir_echelle(norm_x, bas, haut, 0, self.largeur_ecran)
        y = convertir_echelle(norm_y, bas, haut, 0, self.hauteur_ecran)
        self.historique.append((x, y))
        moy_x = sum(p[0] for p in self.historique) / len(self.historique)
        moy_y = sum(p[1] for p in self.historique) / len(self.historique)
        return int(borner(moy_x, 0, self.largeur_ecran - 1)), int(borner(moy_y, 0, self.hauteur_ecran - 1))

    def aller_vers(self, position):
        """Déplace le curseur vers une position normalisée (x, y) entre 0 et 1."""
        if not self.actif:
            return 0, 0
        cible_x, cible_y = self._vers_ecran(position[0], position[1])

        if self.pos_x is not None and self.pos_y is not None:
            if abs(cible_x - self.pos_x) <= self.zone_morte_px and abs(cible_y - self.pos_y) <= self.zone_morte_px:
                return self.pos_x, self.pos_y

        if self.uinput is not None:
            try:
                self.uinput.write(e.EV_ABS, e.ABS_X, cible_x)
                self.uinput.write(e.EV_ABS, e.ABS_Y, cible_y)
                self.uinput.syn()
                self.pos_x, self.pos_y = cible_x, cible_y
                return cible_x, cible_y
            except Exception:
                pass

        try:
            pyautogui.moveTo(cible_x, cible_y)
            self.pos_x, self.pos_y = cible_x, cible_y
        except Exception:
            pass
        return cible_x, cible_y

    def cliquer(self):
        """Effectue un clic gauche à l'endroit actuel sans déplacer le curseur."""
        maintenant = time.time()
        if not self.actif or (maintenant - self.dernier_clic) < self.delai_clic:
            return False

        if self.uinput is not None:
            try:
                self.uinput.write(e.EV_KEY, e.BTN_LEFT, 1)
                self.uinput.syn()
                time.sleep(0.015)
                self.uinput.write(e.EV_KEY, e.BTN_LEFT, 0)
                self.uinput.syn()
                self.dernier_clic = maintenant
                return True
            except Exception:
                pass

        try:
            pyautogui.click()
            self.dernier_clic = maintenant
            return True
        except Exception:
            return False

    def reinitialiser(self):
        self.pos_x = None
        self.pos_y = None
        self.historique.clear()

    def fermer(self):
        if self.uinput is not None:
            try:
                self.uinput.close()
            except Exception:
                pass
            self.uinput = None


class Molette:
    """Gère le défilement vertical via uinput ou PyAutoGUI."""

    def __init__(self, sensibilite=3, zone_morte=0.015):
        self.sensibilite = sensibilite
        self.zone_morte = zone_morte
        self.actif = False
        self.y_precedent = None
        try:
            self.uinput = UInput({e.EV_REL: [e.REL_WHEEL]}, name="visioncontrol-virtual-wheel") if HAS_UINPUT else None
        except Exception:
            self.uinput = None

    def definir_actif(self, actif):
        self.actif = actif
        if not actif:
            self.y_precedent = None

    def defiler(self, position_y):
        if not self.actif:
            return 0
        if self.y_precedent is None:
            self.y_precedent = position_y
            return 0

        ecart = position_y - self.y_precedent
        if abs(ecart) <= self.zone_morte:
            return 0

        crans = self.sensibilite if ecart < 0 else -self.sensibilite
        self.y_precedent = position_y
        if self.uinput is not None:
            try:
                self.uinput.write(e.EV_REL, e.REL_WHEEL, crans)
                self.uinput.syn()
                return crans
            except Exception:
                pass
        try:
            pyautogui.scroll(crans)
        except Exception:
            pass
        return crans

    def reinitialiser(self):
        self.y_precedent = None

    def fermer(self):
        if self.uinput is not None:
            try:
                self.uinput.close()
            except Exception:
                pass
            self.uinput = None


class Systeme:
    """Gère le volume audio et la luminosité écran sous Linux."""

    def __init__(self):
        self.volume_actuel, self.temps_volume = 50, 0.0
        self.luminosite_actuelle, self.temps_luminosite = 50, 0.0
        self.outil_audio = "pactl" if shutil.which("pactl") else ("amixer" if shutil.which("amixer") else None)
        self.outil_lum, self.max_lum = self._detecter_luminosite()

    def _detecter_luminosite(self):
        try:
            res = subprocess.run(
                ["busctl", "--user", "get-property", "com.system76.CosmicSettingsDaemon",
                 "/com/system76/CosmicSettingsDaemon", "com.system76.CosmicSettingsDaemon", "MaxDisplayBrightness"],
                capture_output=True, text=True, check=True, timeout=1.0,
            )
            morceaux = res.stdout.strip().split()
            if len(morceaux) >= 2 and morceaux[0] == "i":
                return "cosmic", int(morceaux[1])
        except Exception:
            pass
        return ("brightnessctl", 100) if shutil.which("brightnessctl") else ("simulation", 100)

    def regler_volume(self, pourcentage):
        maintenant = time.time()
        valeur = int(borner(pourcentage, 0, 100))
        if not self.outil_audio or (maintenant - self.temps_volume) < 0.08 or abs(valeur - self.volume_actuel) < 2:
            return False
        cmd = (["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{valeur}%"]
               if self.outil_audio == "pactl"
               else ["amixer", "-D", "pulse", "sset", "Master", f"{valeur}%"])
        subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.volume_actuel, self.temps_volume = valeur, maintenant
        return True

    def regler_luminosite(self, pourcentage):
        maintenant = time.time()
        valeur = int(borner(pourcentage, 10, 100))
        if (maintenant - self.temps_luminosite) < 0.08 or abs(valeur - self.luminosite_actuelle) < 2:
            return False
        if self.outil_lum == "cosmic":
            brut = int((valeur / 100.0) * self.max_lum)
            subprocess.run(
                ["busctl", "--user", "set-property", "com.system76.CosmicSettingsDaemon",
                 "/com/system76/CosmicSettingsDaemon", "com.system76.CosmicSettingsDaemon",
                 "DisplayBrightness", "i", str(brut)],
                check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        elif self.outil_lum == "brightnessctl":
            subprocess.run(["brightnessctl", "set", f"{valeur}%"], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.luminosite_actuelle, self.temps_luminosite = valeur, maintenant
        return True
