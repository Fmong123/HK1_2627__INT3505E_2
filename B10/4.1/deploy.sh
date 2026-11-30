#!/usr/bin/env bash
set -euo pipefail

SHA="${1:?Usage: deploy.sh <git_sha>}"
IMAGE="ghcr.io/${GITHUB_REPO:-your-user/your-repo}:${SHA}"
CONTAINER="flask-api"
PREV_IMAGE=$(docker inspect --format='{{.Config.Image}}' "$CONTAINER" 2>/dev/null || true)

echo "Pulling $IMAGE..."
docker pull "$IMAGE"

docker stop "$CONTAINER" 2>/dev/null || true
docker rm "$CONTAINER" 2>/dev/null || true

docker run -d --name "$CONTAINER" --restart unless-stopped -p 8000:8000 "$IMAGE"

# Kiểm tra readiness (/healthz)
sleep 3
if curl -fsS http://127.0.0.1:8000/healthz >/dev/null; then
  echo "Deploy OK: $IMAGE"
  exit 0
fi

# Rollback nếu không đạt
echo "Readiness failed! Rolling back..."
docker stop "$CONTAINER" 2>/dev/null || true
docker rm "$CONTAINER" 2>/dev/null || true
if [ -n "$PREV_IMAGE" ]; then
  docker run -d --name "$CONTAINER" --restart unless-stopped -p 8000:8000 "$PREV_IMAGE"
  echo "Rolled back to $PREV_IMAGE"
fi
exit 1
