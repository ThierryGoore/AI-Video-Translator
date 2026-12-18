# AI Video Translator

Plateforme de doublage automatique de vidéos : transcription (Whisper), traduction, voix de synthèse,
synchronisation, sous-titres et rendu MP4. Django + DRF + Celery + PostgreSQL + Redis, Next.js + TypeScript + Tailwind.

## Démarrage (Docker)

```bash
cp .env.example .env        # renseigner les secrets et les clés des fournisseurs choisis
docker compose up --build   # API :8000, web :3000, console MinIO :9001
```

**Voix Piper (TTS local)** : télécharger des modèles `*.onnx` + `*.onnx.json` (ex. `fr_FR-siwis-medium`,
`en_US-amy-medium`) dans le volume `piper-voices` (`/opt/piper-voices`). Sans voix pour la langue cible,
la création d'un run est refusée avec un message explicite. Alternative sans modèles locaux :
`TTS_PROVIDER=providers.tts.openai_tts.OpenAITTSProvider` + `OPENAI_API_KEY`.

**Traduction** : `ANTHROPIC_API_KEY` (défaut) ou `TRANSLATION_PROVIDER=providers.translation.deepl.DeepLTranslationProvider` + `DEEPL_API_KEY`.

**GPU** : `WHISPER_DEVICE=cuda` et réservation GPU sur `worker-gpu` (voir commentaire dans `docker-compose.yml`).

## Développement

```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest      # 34 tests
cd frontend && npm ci && npm run lint && npm test && npm run build
```
API documentée : `/api/docs/` (Swagger) et `/api/schema/` (OpenAPI).

## Changer de fournisseur IA
Chaque port (`providers/base.py`) est un `Protocol`. Un fournisseur = une classe avec `name` et les méthodes du port ;
on l'active en changeant la variable d'environnement correspondante (chemin pointé). Aucune modification des étapes.

## Pipeline
`ingest → transcription → diarization → segmentation → translation → tts → synchronization → subtitles → rendering`
Files Celery `cpu` / `gpu`. Chaque étape est idempotente et conserve ses artefacts ; « Reprendre » relance à l'étape en échec.
Erreurs transitoires (réseau, 429, 5xx) : 4 essais avec backoff ; erreurs définitives : échec immédiat, crédits remboursés.

## État du MVP — ce qui est vérifié, et ce qui ne l'est pas
Voir `docs/status.md`.
