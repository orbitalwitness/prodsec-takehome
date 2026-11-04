default:
    @just --list

# Build and start everything. The API is at http://localhost:8000/docs
up:
    @cp -n .env.example .env 2>/dev/null || true
    docker compose up --build -d
    @echo "API docs: http://localhost:8000/docs"

down:
    docker compose down

# Remove all data and start again from the seeded state
reset:
    docker compose down -v
    @rm -f uploads/*.pdf

logs:
    docker compose logs -f backend

test:
    docker compose exec backend uv run --no-sync pytest
