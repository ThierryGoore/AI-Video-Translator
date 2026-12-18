# État réel du MVP

## Vérifié par des tests automatisés (34 backend + 3 frontend) et un test live
- Comptes (JWT en cookies httpOnly, refresh, logout), isolation entre utilisateurs, throttling d'authentification.
- Upload avec validation réelle par ffprobe (extension, taille, durée, flux vidéo ET audio).
- Pipeline complet de bout en bout avec **vrais FFmpeg** : audio extrait, segmentation, diarisation, traduction,
  synthèse, synchronisation (atempo borné 0,85–1,25), SRT/VTT, mix avec ducking, MP4 final (vidéo + audio + sous-titres).
- Sous-titres incrustés (libass), option « sans audio d'origine ».
- Échec définitif → remboursement → reprise à l'étape en échec (sans refaire les précédentes) ; erreurs transitoires
  retentées ; abandon après 4 essais ; annulation + remboursement ; grand livre de crédits immuable.
- Suppression d'un projet → suppression des fichiers. Flux SSE. Génération du schéma OpenAPI.
- Adaptateurs réels (LLM, DeepL, Piper, OpenAI TTS) testés sur leur logique (format des requêtes, parsing, mapping
  d'erreurs HTTP) avec des réponses HTTP simulées.
- Test live : API + frontend Next (proxy, cookies, upload, SSE, téléchargement) avec les doublures de test.

## NON vérifié dans cet environnement (à valider chez vous)
- **Whisper, pyannote, Piper et les API Anthropic/DeepL/OpenAI n'ont pas été exécutés pour de vrai** (pas de modèles ni
  de clés ici). Les tests de pipeline utilisent des doublures de test (`backend/tests/fakes.py`) qui ne sont référencées
  que par `config/settings/test.py`, jamais par dev/prod. Premier test réel recommandé : une vidéo courte de 30 s.
- PostgreSQL, Redis, MinIO/S3 et les Dockerfiles/compose : écrits mais non exécutés ici (tests sur SQLite, Celery eager).
- La qualité de synchronisation/voix dépend du fournisseur et des voix choisies.

## Écarts par rapport au plan initial (assumés)
- Upload : multipart direct vers Django (validé par ffprobe), pas d'URL présignée S3. Suffisant pour ≤ 1 Go ; à revoir si besoin.
- Horodatage par mot non conservé (segments de phrases uniquement). Diarisation : `none` par défaut (un seul intervenant,
  explicitement) ; pyannote est disponible mais exige `HF_TOKEN` et l'acceptation de sa licence.
- Pas de clonage de voix, de séparation voix/fond (Demucs), d'édition manuelle des segments ni de paiement Stripe :
  ces fonctions ne sont **pas** exposées dans l'interface.
- Crédits : le solde est affiché ; il n'y a pas d'achat en ligne. L'octroi à l'inscription est réglé par `SIGNUP_CREDIT_MINUTES`.
- Annuler un run n'interrompt pas l'étape en cours ; il empêche l'étape suivante et rembourse.
- Le flux SSE occupe un thread par client ouvert (gunicorn `--threads` configuré) ; passer à ASGI si l'audience grandit.
- Auth : cookies `SameSite=Lax` (protection CSRF par navigateur), sans jeton CSRF dédié.
