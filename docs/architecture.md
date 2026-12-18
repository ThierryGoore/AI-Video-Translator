# Architecture

Voir README (pipeline, providers) et `/api/docs/`. Résumé des responsabilités :
accounts (auth) · projects · media (ffprobe/ffmpeg, upload) · transcription (+ segmentation) · speakers (diarisation)
· translation · voices · dubbing (TTS + synchronisation) · subtitles · rendering (mix + mux) · jobs (exécuteur Celery,
reprise) · billing (grand livre) · notifications. Les services sont testables sans Celery ; les tâches ne font
qu'orchestrer. Les ports IA vivent dans `backend/providers/`.
