"""Interface graphique simple (inspirée du HTML/JS)."""

from dependance.moteur_ui import Fenetre, bouton, ligne, texte, zone_video


def creer_interface(actions, sur_image=None, sur_fermeture=None):
    """Construit la fenêtre compacte en bas à gauche de l'écran."""
    elements = [
        ligne(
            texte("VisionControl", couleur="bleu", gras=True, taille="13sp", largeur=0.40),
            texte("[DÉSACTIVÉ]", nom="mode", couleur="gris_clair", gras=True, taille="12sp", largeur=0.35),
            bouton("Épinglé", nom="btn_epingle", couleur="bleu", clic=actions["epingle"], largeur=0.25),
            hauteur=0.08,
        ),
        zone_video(nom="video", hauteur=0.58),
        texte("Cliquez sur 'Caméra'", nom="info_camera", couleur="gris_clair", taille="12sp", hauteur=0.07),
        texte("Geste : Aucun | Action : En attente", nom="statut", couleur="blanc", taille="11sp", hauteur=0.10),
        ligne(
            bouton("Caméra", nom="btn_camera", couleur="bleu", clic=actions["camera"]),
            bouton("Activer", nom="btn_controle", couleur="gris", clic=actions["controle"]),
            bouton("URGENCE", nom="btn_urgence", couleur="rouge", clic=actions["urgence"]),
            hauteur=0.17,
        ),
    ]
    return Fenetre(
        titre="VisionControl",
        largeur=440,
        hauteur=360,
        elements=elements,
        sur_image=sur_image,
        sur_fermeture=sur_fermeture,
        fps=30,
    )


def mettre_a_jour_etat(fenetre, mode, geste, nombre_doigts, action):
    """Met à jour le badge de mode et la barre de statut."""
    if mode == "ACTIF":
        couleur_mode = "vert"
    elif mode == "EN PAUSE":
        couleur_mode = "jaune"
    else:
        couleur_mode = "gris_clair"

    fenetre.modifier("mode", texte_valeur=f"[{mode}]", couleur=couleur_mode)
    fenetre.modifier("statut", texte_valeur=f"{geste} ({nombre_doigts}d) -> {action}")


def actualiser_boutons(fenetre, camera_active=None, controle_actif=None, epingle=None):
    """Met à jour l'apparence des boutons selon l'état courant."""
    if camera_active is True:
        fenetre.modifier("btn_camera", texte_valeur="Arrêter", couleur_fond="jaune")
    elif camera_active is False:
        fenetre.modifier("btn_camera", texte_valeur="Caméra", couleur_fond="bleu")

    if controle_actif is True:
        fenetre.modifier("btn_controle", texte_valeur="Désactiver", couleur_fond="vert")
    elif controle_actif is False:
        fenetre.modifier("btn_controle", texte_valeur="Activer", couleur_fond="gris")

    if epingle is True:
        fenetre.modifier("btn_epingle", texte_valeur="Épinglé", couleur_fond="bleu")
    elif epingle is False:
        fenetre.modifier("btn_epingle", texte_valeur="Flottant", couleur_fond="gris")
