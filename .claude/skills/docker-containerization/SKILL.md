---
name: docker-containerization
description: Create secure, reproducible Docker images and container workflows.
---

# Docker and Containerization

- Inspect application runtime, dependencies, entrypoints, and ports before writing Dockerfiles.
- Use multi-stage builds where they reduce image size or keep build tools out of runtime images.
- Pin base image versions; avoid `latest` for deployable images.
- Use `.dockerignore` to exclude `.git`, virtual environments, caches, local data, `.env`, credentials, and test artifacts not needed in runtime.
- Run containers as non-root where possible.
- Do not bake secrets into image layers or build arguments.
- Use exec-form `CMD`/`ENTRYPOINT` and handle SIGTERM gracefully.
- Expose only required ports and provide a meaningful health check where appropriate.
- Tag images with immutable identifiers such as Git commit SHA; optionally add a human-readable release tag.
- Verify both image build and actual container startup.
- Keep frontend and backend independently buildable and deployable.

## Teaching & Learning Mode
- Teach step by step so the user can independently write and maintain Dockerfiles.
- Explain instruction syntax (`FROM`, `WORKDIR`, `COPY`, `RUN`, `USER`, `EXPOSE`, `CMD`), multi-stage rationale, and troubleshooting commands (`docker build`, `docker logs`, `docker exec`).
