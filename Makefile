.PHONY: up down build logs shell-backend shell-frontend migrate seed test clean help

# ─── Docker ───────────────────────────────────────────────────────────────────

up:
	docker-compose up --build

up-d:
	docker-compose up --build -d

down:
	docker-compose down

down-v:
	docker-compose down -v

build:
	docker-compose build --no-cache

logs:
	docker-compose logs -f

logs-backend:
	docker-compose logs -f backend

logs-worker:
	docker-compose logs -f worker

logs-frontend:
	docker-compose logs -f frontend

ps:
	docker-compose ps

restart-backend:
	docker-compose restart backend worker

# ─── Database ─────────────────────────────────────────────────────────────────

migrate:
	docker-compose exec backend alembic upgrade head

migrate-down:
	docker-compose exec backend alembic downgrade -1

migrate-gen:
	@read -p "Migration name: " name; \
	docker-compose exec backend alembic revision --autogenerate -m "$$name"

migrate-history:
	docker-compose exec backend alembic history

psql:
	docker-compose exec postgres psql -U absa_user -d absa_db

# ─── Seed ─────────────────────────────────────────────────────────────────────

seed:
	docker-compose exec backend python /app/../seed.py

seed-local:
	cd backend && python ../seed.py

# ─── Shells ───────────────────────────────────────────────────────────────────

shell-backend:
	docker-compose exec backend bash

shell-frontend:
	docker-compose exec frontend sh

shell-worker:
	docker-compose exec worker bash

# ─── Testing ──────────────────────────────────────────────────────────────────

test-backend:
	docker-compose exec backend python -m pytest tests/ -v

test-backend-local:
	cd backend && python -m pytest tests/ -v

# ─── Frontend ─────────────────────────────────────────────────────────────────

npm-install:
	docker-compose exec frontend npm install

type-check:
	docker-compose exec frontend npm run type-check

lint:
	docker-compose exec frontend npm run lint

# ─── Cleanup ──────────────────────────────────────────────────────────────────

clean:
	docker-compose down -v --remove-orphans
	docker system prune -f

clean-all:
	docker-compose down -v --remove-orphans
	docker system prune -af

# ─── Help ─────────────────────────────────────────────────────────────────────

help:
	@echo ""
	@echo "ABSA Platform — Make Commands"
	@echo "────────────────────────────────────────────"
	@echo "  make up              Build and start all services"
	@echo "  make up-d            Start in background (detached)"
	@echo "  make down            Stop all services"
	@echo "  make down-v          Stop + remove volumes"
	@echo "  make logs            Tail all logs"
	@echo "  make logs-backend    Tail backend logs"
	@echo "  make migrate         Run Alembic migrations"
	@echo "  make migrate-gen     Generate new migration"
	@echo "  make psql            Connect to PostgreSQL"
	@echo "  make seed            Seed demo data"
	@echo "  make shell-backend   Shell into backend container"
	@echo "  make test-backend    Run backend tests"
	@echo "  make type-check      TypeScript type check"
	@echo "  make clean           Remove all containers + volumes"
	@echo ""
