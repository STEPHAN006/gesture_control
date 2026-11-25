# Guide de l'Étudiant — VisionControl

Bienvenue dans le guide pédagogique du projet **VisionControl**.  
Ce document a été spécialement conçu pour vous permettre de comprendre en profondeur l'ensemble de l'application, d'expliquer chaque choix d'implémentation lors de votre soutenance et de pouvoir **reproduire manuellement sur papier ou sur machine les algorithmes clés** si votre professeur vous interroge au tableau.

---

## Sommaire

1. [Architecture Complète du Projet](#1-architecture-complète-du-projet)
2. [Rôle Détaillé de Chaque Fichier Python](#2-rôle-détaillé-de-chaque-fichier-python)
3. [Explication des Fonctions Clés](#3-explication-des-fonctions-clés)
4. [Le Flux de Données Étape par Étape](#4-le-flux-de-données-étape-par-étape)
5. [Comprendre les 21 Repères Anatomiques MediaPipe](#5-comprendre-les-21-repères-anatomiques-mediapipe)
6. [Algorithme de Comptage des Doigts (Vertical vs Latéral)](#6-algorithme-de-comptage-des-doigts)
7. [Distance Euclidienne et Détection du Pincement](#7-distance-euclidienne-et-détection-du-pincement)
8. [Conversion de Coordonnées (Caméra vers Écran) & Lissage](#8-conversion-de-coordonnées-caméra-vers-écran--lissage)
9. [Mécanisme de Rafraîchissement Kivy (Clock Loop)](#9-mécanisme-de-rafraîchissement-kivy-clock-loop)
10. [Blocs de Code Essentiels à Savoir Reproduire Manuellement](#10-blocs-de-code-essentiels-à-savoir-reproduire-manuellement)

---

## 1. Architecture Complète du Projet

L'application respecte le principe fondamental de **séparation des responsabilités** (Single Responsibility Principle) :

```text
VisionControl/
├── main.py                     # Orchestrateur central et application Kivy
├── config.py                   # Constantes globales (évite les nombres magiques)
├── core/                       # Algorithmes de vision et contrôleurs système
│   ├── camera.py               # Flux vidéo OpenCV
│   ├── hand_detector.py        # Détecteur MediaPipe
│   ├── finger_counter.py       # Comptage géométrique des doigts
│   ├── gesture_recognizer.py   # Machine à états des gestes
│   ├── gesture_stabilizer.py   # Filtre temporel anti-saccades
│   ├── calibration.py          # Repère caméra -> repère écran & lissage
│   ├── mouse_controller.py     # Pilotage souris & clic PyAutoGUI
│   ├── scroll_controller.py    # Défilement vertical haut/bas
│   └── volume_controller.py    # Commandes sonores Linux
├── ui/                         # Interface graphique Kivy
│   ├── dashboard.py            # Assemblage général des panneaux
│   ├── camera_view.py          # Affichage de la frame OpenCV
│   ├── settings_view.py        # Sliders de configuration
│   └── history_view.py         # Journal des actions
├── utils/
│   └── helpers.py              # Mathématiques pures (distance, clamp, map)
├── assets/models/
│   └── hand_landmarker.task    # Poids du réseau de neurones pré-entraîné
└── tests/                      # Validation unitaire
    ├── test_finger_counter.py
    ├── test_gesture_recognizer.py
    └── test_end_to_end.py
```

---

## 2. Rôle Détaillé de Chaque Fichier Python

| Fichier | Responsabilité Unique |
|---|---|
| **`config.py`** | Déclare toutes les constantes : dimensions, seuils de clic, couleurs, noms de gestes. |
| **`utils/helpers.py`** | Fournit les calculs mathématiques purs sans dépendances externes. |
| **`core/camera.py`** | Ouvre, capture et libère proprement la webcam via OpenCV. |
| **`core/hand_detector.py`** | Initialise le modèle MediaPipe, détecte les 21 landmarks et dessine le squelette. |
| **`core/finger_counter.py`** | Analyse la position relative des articulations pour déterminer les doigts levés. |
| **`core/gesture_recognizer.py`** | Classe la position de la main dans l'un des 6 gestes gérés. |
| **`core/gesture_stabilizer.py`** | Filtre les faux positifs en exigeant une détection sur plusieurs images consécutives. |
| **`core/calibration.py`** | Mappe la zone utile de la caméra vers l'écran avec une marge et un tampon de lissage. |
| **`core/mouse_controller.py`** | Pilotage souris & clic PyAutoGUI avec support kernel Linux `uinput` (Wayland). |
| **`core/scroll_controller.py`** | Défilement vertical haut/bas compatible Wayland et X11. |
| **`core/volume_controller.py`** | Lit l'écart pouce-index et communique avec `pactl` ou `amixer`. |
| **`ui/camera_view.py`** | Convertit les matrices d'images BGR NumPy en textures d'affichage Kivy. |
| **`ui/history_view.py`** | Affiche un défilement horodaté des actions exécutées. |
| **`ui/settings_view.py`** | Permet à l'utilisateur d'ajuster le lissage et la vitesse de défilement. |
| **`ui/dashboard.py`** | Agence les composants visuels avec un thème sombre épuré. |
| **`main.py`** | Démarre Kivy et cadranne la boucle `Clock.schedule_interval` à 30 images par seconde. |

---

## 3. Explication des Fonctions Clés

### `core/camera.py` -> `read_frame()`
Lit une frame brute depuis OpenCV, vérifie son intégrité, puis applique un `cv2.flip(frame, 1)` (inversion horizontale).  
*Pourquoi ?* Pour un humain, bouger sa main droite vers la droite doit déplacer le curseur vers la droite de l'écran. L'effet miroir est indispensable à l'ergonomie.

### `core/hand_detector.py` -> `find_hands(frame)`
Convertit la frame BGR en RGB (requis par les réseaux de neurones MediaPipe), crée un `mp.Image` et exécute `self.detector.detect()`. Dessine ensuite les cercles et segments du squelette avec OpenCV.

### `core/finger_counter.py` -> `count_raised_fingers(landmarks)`
Appelle `is_thumb_raised` pour le pouce et `is_finger_raised` pour les 4 autres doigts. Retourne le nombre total (0 à 5) et un tableau booléen de 5 éléments.

### `core/gesture_recognizer.py` -> `recognize_gesture(landmarks)`
Évalue dans un ordre strict de priorité les conditions géométriques pour classifier le geste courant.

### `core/gesture_stabilizer.py` -> `update(raw_gesture)`
Compteur de persistance : incrémente un compteur si le geste candidat est identique au geste précédent. Dès que le seuil de frames consécutives (5) est atteint, le geste officiel est mis à jour.

### `core/mouse_controller.py` -> `click()`
Vérifie si $(t_{actuel} - t_{dernier\_clic}) \ge 0.35\text{ s}$. Si oui, appelle `pyautogui.click()` et réinitialise l'horloge. Sinon, rejette le clic.

---

## 4. Le Flux de Données Étape par Étape

```mermaid
sequenceDiagram
    participant WebCam as Webcam OpenCV
    participant Detector as HandDetector
    participant Counter as FingerCounter
    participant Recognizer as GestureRecognizer
    participant Stabilizer as GestureStabilizer
    participant Controller as Mouse / Scroll / Volume
    participant UI as Interface Kivy

    loop 30 fois par seconde (Clock)
        WebCam->>Detector: Frame brute BGR (640x480)
        Detector->>Detector: Inférence MediaPipe (21 landmarks)
        Detector->>Counter: Coordonnées normalisées (x, y)
        Counter->>Recognizer: Doigts levés [P, I, M, A, Aur]
        Recognizer->>Stabilizer: Geste brut instantané
        Stabilizer->>Controller: Geste stable validé (>= 5 frames)
        Controller->>Controller: Action système (PyAutoGUI / pactl)
        Detector->>UI: Frame annotée (Texture BGR)
        Stabilizer->>UI: Geste & Action mise à jour
    end
```

---

## 5. Comprendre les 21 Repères Anatomiques MediaPipe

MediaPipe numérote chaque point clé de la main de **0 à 20** :

```text
               8 (Bout Index)    12 (Bout Majeur)   16 (Bout Annulaire)
                   |                 |                  |
               7 (DIP)           11 (DIP)           15 (DIP)       20 (Bout Auriculaire)
                   |                 |                  |                  |
               6 (PIP)           10 (PIP)           14 (PIP)           19 (DIP)
                   |                 |                  |                  |
 4 (Bout Pouce)5 (MCP)            9 (MCP)           13 (MCP)           18 (PIP)
       \           \                 |                 /                   |
     3 (IP)         \________________|________________/                17 (MCP)
        \                                                                 /
      2 (MCP)                                                            /
          \                                                             /
        1 (CMC)                                                        /
            \_________________________________________________________/
                                        0 (Poignet / Wrist)
```

### Vocabulaire anatomique :
- **TIP** : Bout du doigt (extrémité distale).
- **DIP** : Articulation interphalangienne distale.
- **PIP** : Articulation interphalangienne proximale.
- **MCP** : Articulation métacarpo-phalangienne (base du doigt sur la paume).
- **CMC** : Articulation carpo-métacarpienne (base du pouce).

---

## 6. Algorithme de Comptage des Doigts

### Pour les 4 doigts verticaux (Index, Majeur, Annulaire, Auriculaire)

Dans le système de coordonnées image :
- L'axe $X$ va de gauche (0) à droite ($W$).
- L'axe $Y$ va du haut (0) vers le bas ($H$).

Par conséquent, **plus un point est haut sur l'écran, plus sa coordonnée $Y$ est petite** :
$$Y_{\text{TIP}} < Y_{\text{PIP}} \implies \text{Doigt levé}$$

```python
def is_finger_raised(landmarks, tip_id, pip_id):
    # Si le bout est plus haut que l'articulation, Y est inférieur
    return landmarks[tip_id]["y"] < landmarks[pip_id]["y"]
```

### Pour le pouce (Mouvement latéral)

Le pouce ne se plie pas verticalement. Il est opposable et se déplace latéralement par rapport au reste de la main.  
Pour savoir s'il est écarté (ouvert) ou replié, on compare la distance entre le bout du pouce (`THUMB_TIP`, index 4) et la base du petit doigt (`PINKY_MCP`, index 17) par rapport à l'articulation intermédiaire (`THUMB_IP`, index 3) :

$$\text{Distance}(4, 17) > \text{Distance}(3, 17) \implies \text{Pouce écarté (levé)}$$

Cette formule géométrique est remarquable : elle fonctionne **aussi bien pour la main gauche que pour la main droite**, quelle que soit l'orientation de la main dans l'espace.

---

## 7. Clic gauche (Index + Auriculaire) et Contrôle 2 Mains (Volume X / Luminosité Y)

### A. Le Clic "Index + Auriculaire" (Les Cornes 🤘)
Pour cliquer précisément sur une cible (lien Chrome, bouton) :
1. L'utilisateur pointe avec son index : le curseur se déplace fluidement.
2. Lorsqu'il arrive sur sa cible, **il lève son auriculaire** (petit doigt) tout en maintenant l'index levé (majeur et annulaire restent repliés).
3. Dès que l'auriculaire est levé :
   - Le déplacement du curseur est **immédiatement figé** sur la cible (évite tout tremblement ou glissement au moment du clic).
   - Un clic gauche matériel est émis à la position exacte où l'index s'est arrêté.
   - Dès que le petit doigt est rabaissé, le déplacement de la souris reprend normalement.

```python
def is_rock_click_gesture(statut_doigts):
    pouce, index, majeur, annulaire, auriculaire = statut_doigts
    return index and auriculaire and not majeur and not annulaire
```

### B. Contrôle à Deux Mains avec Exclusion Mutuelle Stricte (Volume vs Luminosité)
Pour éviter tout conflit ou modification accidentelle, **le volume et la luminosité ne changent jamais simultanément**.

Dès que 2 mains sont présentées, le système analyse l'écart initial pour verrouiller le mode :
1. **Index sur la même hauteur ($\Delta X \ge \Delta Y$) -> Mode VOLUME verrouillé** :
   - Seul l'écart horizontal $|x_{\text{index1}} - x_{\text{index2}}|$ agit sur le **Volume sonore**.
   - **La luminosité reste strictement figée**.
2. **Index espacés en hauteur ($\Delta Y > \Delta X$) -> Mode LUMINOSITÉ verrouillé** :
   - Seul l'écart vertical $|y_{\text{index1}} - y_{\text{index2}}|$ agit sur la **Luminosité de l'écran**.
   - **Le volume reste strictement figé**.
3. **Réinitialisation automatique** :
   - Dès qu'une main est retirée du champ, le verrouillage est libéré. L'utilisateur peut ainsi choisir un nouveau mode lors de la prochaine présentation des deux mains.

$$\text{Volume} = \text{map}(|x_1 - x_2|, 0.08, 0.55, 0\%, 100\%)$$
$$\text{Luminosité} = \text{map}(|y_1 - y_2|, 0.05, 0.45, 10\%, 100\%)$$

---

## 8. Conversion de Coordonnées (Caméra vers Écran) & Lissage

### Problème de la zone morte (Marge active)
Une caméra a un ratio différent d'un écran, et l'utilisateur ne peut pas amener son doigt jusqu'au bord physique de la caméra sans risquer de sortir du champ.  
Nous définissons une marge de sécurité de **15%** :
- L'intervalle de travail utile dans la caméra est $[0.15, 0.85]$.
- Tout point inférieur à 0.15 est projeté à $0\text{ px}$ sur l'écran.
- Tout point supérieur à 0.85 est projeté à $1920\text{ px}$ sur l'écran.

### Fonction d'interpolation linéaire (`map_range`) :

$$\text{Écran}_X = \frac{\text{Norm}_X - \text{Min}_{\text{in}}}{\text{Max}_{\text{in}} - \text{Min}_{\text{in}}} \times \text{Écran}_{\text{Largeur}}$$

```python
def map_range(valeur, in_min, in_max, out_min, out_max):
    ratio = (valeur - in_min) / (in_max - in_min)
    ratio = max(0.0, min(1.0, ratio)) # Saturation (clamp)
    return out_min + ratio * (out_max - out_min)
```

### Lissage par Moyenne Mobile (Moving Average)
La main humaine tremble naturellement de quelques millimètres, ce qui provoque des tremblements désagréables du curseur.  
Nous enregistrons les $N$ dernières positions dans une file FIFO (`deque(maxlen=N)`) et calculons la moyenne arithmétique :

$$\bar{X} = \frac{1}{N}\sum_{i=1}^N X_i, \quad \bar{Y} = \frac{1}{N}\sum_{i=1}^N Y_i$$

---

## 9. Mécanisme de Rafraîchissement Kivy (Clock Loop)

Kivy fonctionne sur une boucle d'événements asynchrone (*Event Loop*).  
Pour traiter les images de la webcam sans bloquer l'interface graphique :

```python
from kivy.clock import Clock

# Planifie l'appel de process_frame_loop 30 fois par seconde (30 FPS)
Clock.schedule_interval(self.process_frame_loop, 1.0 / 30.0)
```

À chaque itération :
1. Une image est lue et annotée.
2. La texture Kivy est mise à jour avec `texture.blit_buffer(donnees_bgr)`.
3. Les libellés d'état sont rafraîchis.
4. Si l'utilisateur clique sur la fenêtre (bouton ou slider), l'interface reste parfaitement réactive car chaque tour de boucle prend moins de $15\text{ ms}$.

---

## 10. Blocs de Code Essentiels à Savoir Reproduire Manuellement

Voici les 4 algorithmes que votre professeur peut vous demander d'écrire au tableau :

### Algorithme 1 : Distance Euclidienne 2D
```python
def distance_2d(p1, p2):
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    return (dx**2 + dy**2) ** 0.5
```

### Algorithme 2 : Détection d'un doigt vertical levé
```python
def est_doigt_leve(landmarks, id_bout, id_articulation):
    # Dans l'image, le haut a une valeur Y plus faible
    return landmarks[id_bout]["y"] < landmarks[id_articulation]["y"]
```

### Algorithme 3 : Stabilisateur de geste (Anti-rebond)
```python
class Stabilisateur:
    def __init__(self, seuil=5):
        self.seuil = seuil
        self.geste_candidat = "Aucun"
        self.compteur = 0
        self.geste_valide = "Aucun"

    def actualiser(self, geste_brut):
        if geste_brut == self.geste_candidat:
            self.compteur += 1
        else:
            self.geste_candidat = geste_brut
            self.compteur = 1

        if self.compteur >= self.seuil:
            self.geste_valide = self.geste_candidat

        return self.geste_valide
```

### Algorithme 4 : Projection d'échelle avec saturation (Clamp & Map)
```python
def mapper_valeur(val, min_in, max_in, min_out, max_out):
    ratio = (val - min_in) / (max_in - min_in)
    # Clamp entre 0.0 et 1.0
    if ratio < 0.0:
        ratio = 0.0
    elif ratio > 1.0:
        ratio = 1.0
    return min_out + ratio * (max_out - min_out)
```

---

## Conclusion pour l'Examen

Rappelez-vous des trois arguments clés de votre projet :
1. **Pédagogie et Lisibilité** : Aucun pattern abstrait inutile, chaque fonction fait moins de 25 lignes.
2. **Robustesse et Sécurité** : Déconnexion gérée, arrêt d'urgence matériel et logiciel, pas d'activation intempestive.
3. **Précision** : Stabilisation temporelle anti-saccades et lissage spatial par moyenne glissante.
