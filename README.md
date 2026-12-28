# EyeMouse

Contrôle du pointeur par le regard et les clignements sous Windows. MediaPipe repère les yeux. Une calibration géométrique convertit la position des iris en coordonnées écran. YOLO11n-Pose peut corriger la localisation des pupilles.

## Installation sous Windows avec Python 3.12

Dans PowerShell, depuis ce dossier :

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe interface.py
~~~

Pour utiliser YOLO et lancer la calibration guidée :

~~~powershell
.\.venv\Scripts\python.exe interface.py --yolo --guide
~~~

L’application ouvre la webcam en simulation. Fixez les cibles de **Précision 9 + 5** puis choisissez **Évaluer**. Activez la souris uniquement après vérification. **Échap** suspend le contrôle. Les profils et les mesures restent dans le répertoire local ignoré par Git.

## Organisation

- [01_EyeMouse.ipynb](01_EyeMouse.ipynb) contient le moteur, les formules et les tests simulés. L’interface exécute les cellules marquées « moteur ». Utilisez uniquement une copie de confiance.
- [interface.py](interface.py) gère la fenêtre Tkinter.
- [02_Entrainement_YOLO.ipynb](02_Entrainement_YOLO.ipynb) reproduit le réglage de YOLO. Pour Colab, fournir le fichier models/neuroeye_initial.pt lorsque le carnet le demande.
- [Mesures](resultats_yolo/mesures.json) et [courbes](resultats_yolo/courbes.png).

## Résultats et limites

Sur 534 images de test NeuroEye, l’erreur moyenne de localisation passe de 1,485 à 0,945 pixel dans un recadrage de 40 × 20. La précision du pointeur sur écran dépend de la webcam, de la posture et de la calibration. Elle doit être évaluée séparément.

## Sources

- [NeuroEye v2, mahassan8](https://www.kaggle.com/datasets/mahassan8/neuroeye), CC BY 4.0. Exemples recadrés, transformés et annotés dans le carnet.
- [Google MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker).
- [Ultralytics YOLO11 Pose](https://github.com/ultralytics/ultralytics), poids de départ yolo11n-pose.pt. Les poids NeuroEye résultent de l’adaptation du modèle. Les ressources tierces restent soumises aux conditions de leurs auteurs.
