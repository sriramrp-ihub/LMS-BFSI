# Architecture Modules

This document captures the production-ready backend scaffold baseline.

## Active Layers

- api
- domain
- services
- repositories
- orchestration
- adapters
- events
- workers
- prompt_engine
- retrieval_engine
- context_engine
- scheduler
- policies
- core
- db
- memory
- storage
- vector_store
- middleware
- integrations
- health
- utils

## TODO Groups

- AUTH_LAYER
- RAG_LAYER
- CHAT_SYSTEM
- AI_TEACHER
- WHATSAPP_BOT
- SCORM
- ANALYTICS
- NOTIFICATIONS
- COMPLIANCE
- EVENTS

## Migration Notes

- Keep the modular monolith boundaries stable.
- Preserve backward compatibility until implementation phases replace legacy shims.
- Avoid introducing logic in this scaffold pass.
