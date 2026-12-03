"""Programme principal : relie la caméra, les gestes et le contrôle du PC."""

from dependance.detection_main import DetecteurMains, Stabilisateur
from dependance.pilote_souris import Molette, Souris, Systeme
from gestes import (
    calculer_luminosite_deux_mains,
    calculer_volume_deux_mains,
    calculer_volume_main,
    compter_doigts,
    dessiner_jauge,
    est_clic_rock,
    fermer_camera,
    lire_image,
    ouvrir_camera,
    reconnaitre_geste,
)
from interface import actualiser_boutons, creer_interface, mettre_a_jour_etat


class Application:
    """Orchestre l'état de l'application avec des règles simples."""

    def __init__(self):
        self.camera = None
        self.detecteur = DetecteurMains()
        self.stabilisateur = Stabilisateur(images_requises=5)
        self.souris = Souris()
        self.molette = Molette()
        self.systeme = Systeme()

        self.mode = "DÉSACTIVÉ"
        self.epingle = True
        self.mode_deux_mains = None

        self.fenetre = creer_interface(
            actions={
                "camera": self.basculer_camera,
                "controle": self.basculer_controle,
                "urgence": self.arret_urgence,
                "epingle": self.basculer_epingle,
            },
            sur_image=self.boucle_principale,
            sur_fermeture=self.quitter,
        )
        self.fenetre.hauteur_ecran = self.souris.hauteur_ecran

    def definir_mode(self, nouveau_mode):
        self.mode = nouveau_mode
        actif = (nouveau_mode == "ACTIF")
        self.souris.definir_actif(actif)
        self.molette.definir_actif(actif)
        actualiser_boutons(self.fenetre, controle_actif=actif)

    def basculer_epingle(self):
        self.epingle = not self.epingle
        self.fenetre.definir_epingle(self.epingle)
        actualiser_boutons(self.fenetre, epingle=self.epingle)

    def basculer_camera(self):
        if self.camera is None:
            self.camera = ouvrir_camera()
            if self.camera is not None:
                actualiser_boutons(self.fenetre, camera_active=True)
            else:
                self.fenetre.afficher_ecran_noir("video", "info_camera", "Caméra introuvable.")
        else:
            fermer_camera(self.camera)
            self.camera = None
            actualiser_boutons(self.fenetre, camera_active=False)
            self.fenetre.afficher_ecran_noir("video", "info_camera", "Caméra arrêtée")
            self.arret_urgence()

    def basculer_controle(self):
        if self.mode == "ACTIF":
            self.definir_mode("DÉSACTIVÉ")
        else:
            self.definir_mode("ACTIF")

    def arret_urgence(self):
        self.definir_mode("DÉSACTIVÉ")
        self.souris.reinitialiser()
        self.molette.reinitialiser()
        self.stabilisateur.reinitialiser()
        self.mode_deux_mains = None

    def boucle_principale(self):
        image = lire_image(self.camera)
        if image is None:
            return

        mains = self.detecteur.trouver_mains(image, dessiner=True)

        if len(mains) >= 2:
            action, geste = self.gerer_deux_mains(image, mains[0], mains[1])
            nb_doigts = 2
        elif len(mains) == 1:
            self.mode_deux_mains = None
            nb_doigts, etat = compter_doigts(mains[0])
            geste_brut = reconnaitre_geste(mains[0])
            geste = self.stabilisateur.mettre_a_jour(geste_brut)
            action = self.gerer_une_main(geste, etat, mains[0])
        else:
            self.mode_deux_mains = None
            nb_doigts = 0
            geste = "Aucun"
            action = "Aucune main détectée"
            self.stabilisateur.reinitialiser()
            self.souris.reinitialiser()
            self.molette.reinitialiser()

        self.fenetre.afficher_image("video", image)
        self.fenetre.modifier("info_camera", texte_valeur=f"Flux direct : {image.shape[1]}x{image.shape[0]} px")
        mettre_a_jour_etat(self.fenetre, self.mode, geste, nb_doigts, action)

    def gerer_deux_mains(self, image, main_1, main_2):
        """Mode exclusif : Volume (écart horizontal) ou Luminosité (écart vertical)."""
        x1, y1 = main_1.position("index")
        x2, y2 = main_2.position("index")
        ecart_x = abs(x1 - x2)
        ecart_y = abs(y1 - y2)

        if self.mode_deux_mains is None:
            if ecart_y > ecart_x:
                self.mode_deux_mains = "LUMINOSITE"
            else:
                self.mode_deux_mains = "VOLUME"

        point_1 = main_1.pixel("index")
        point_2 = main_2.pixel("index")

        if self.mode_deux_mains == "VOLUME":
            pourcentage = calculer_volume_deux_mains(ecart_x)
            if self.mode == "ACTIF":
                self.systeme.regler_volume(pourcentage)
            dessiner_jauge(image, point_1, (point_2[0], point_1[1]), f"VOLUME X: {pourcentage}%", (255, 180, 0))
            return f"VOLUME (Axe X) : {pourcentage}% [Luminosité figée]", f"Volume 2 mains ({pourcentage}%)"

        pourcentage = calculer_luminosite_deux_mains(ecart_y)
        if self.mode == "ACTIF":
            self.systeme.regler_luminosite(pourcentage)
        dessiner_jauge(image, point_1, (point_1[0], point_2[1]), f"LUM Y: {pourcentage}%", (0, 255, 255))
        return f"LUMINOSITÉ (Axe Y) : {pourcentage}% [Volume figé]", f"Luminosité 2 mains ({pourcentage}%)"

    def gerer_une_main(self, geste_stable, etat, main):
        """Applique les actions à une main en français simple."""
        if geste_stable == "Paume ouverte (Activer)" and self.mode == "EN PAUSE":
            self.definir_mode("ACTIF")
            return "Contrôle réactivé"

        if geste_stable == "Poing fermé (Pause)" and self.mode == "ACTIF":
            self.definir_mode("EN PAUSE")
            return "Contrôle en pause"

        if self.mode != "ACTIF":
            return f"Mode {self.mode}"

        if est_clic_rock(etat):
            if self.souris.cliquer():
                return "CLIC GAUCHE EFFECTUÉ !"
            return "Index + Auriculaire (maintien)"

        if etat["index"] and not etat["majeur"] and not etat["annulaire"] and not etat["auriculaire"]:
            ecran_x, ecran_y = self.souris.aller_vers(main.position("index"))
            return f"Curseur ({ecran_x}, {ecran_y})"

        if etat["index"] and etat["majeur"] and not etat["annulaire"] and not etat["auriculaire"]:
            _, pos_y = main.position("index")
            crans = self.molette.defiler(pos_y)
            if crans != 0:
                return f"Défilement : {crans:+d}"
            return "Défilement prêt"

        if geste_stable == "Trois doigts (Volume 1 main)":
            pourcentage = calculer_volume_main(main)
            self.systeme.regler_volume(pourcentage)
            return f"Volume 1 main : {pourcentage}%"

        self.souris.reinitialiser()
        self.molette.reinitialiser()
        return "Geste neutre"

    def quitter(self):
        fermer_camera(self.camera)
        self.detecteur.fermer()
        self.souris.fermer()
        self.molette.fermer()

    def lancer(self):
        self.fenetre.lancer()


if __name__ == "__main__":
    Application().lancer()
