up:
	docker compose up -d
	@echo "n8n editor: http://localhost:5678"

down:
	docker compose down

logs:
	docker compose logs -f n8n

.PHONY: up down logs
