DEFAULT_GOAL := build

# Docker configuration
DOCKER_USER := ivantana
IMAGE_NAME := auth-service
TAG := latest
FULL_IMAGE := $(DOCKER_USER)/$(IMAGE_NAME):$(TAG)

# Build the Docker image
build:
	docker build -t $(FULL_IMAGE) .
	docker tag $(FULL_IMAGE) $(DOCKER_USER)/$(IMAGE_NAME):latest

# Build with specific tag
build-tag:
	@read -p "Enter tag version: " tag; \
	docker build -t $(DOCKER_USER)/$(IMAGE_NAME):$$tag .

# Push to Docker Hub
push:
	docker push $(FULL_IMAGE)
	docker push $(DOCKER_USER)/$(IMAGE_NAME):latest

# Push specific tag
push-tag:
	@read -p "Enter tag version to push: " tag; \
	docker push $(DOCKER_USER)/$(IMAGE_NAME):$$tag

# Build and push
deploy: build push

# Run development server
dev:
	uv run uvicorn app.main:app --port 5000 --reload

# Run with Docker
run-docker:
	docker run -p 5000:5000 --env-file .env $(FULL_IMAGE)

# Run with docker-compose
up:
	docker-compose up -d

# Stop docker-compose
down:
	docker-compose down

# View logs
logs:
	docker-compose logs -f

# Clean up Docker images
clean:
	docker rmi $(FULL_IMAGE) || true
	docker rmi $(DOCKER_USER)/$(IMAGE_NAME):latest || true
	docker system prune -f

# Show help
help:
	@echo "Available commands:"
	@echo "  build      - Build Docker image with tag $(FULL_IMAGE)"
	@echo "  build-tag  - Build Docker image with custom tag"
	@echo "  push       - Push image to Docker Hub"
	@echo "  push-tag   - Push specific tag to Docker Hub"
	@echo "  deploy     - Build and push image"
	@echo "  dev        - Run development server"
	@echo "  run-docker - Run containerized app"
	@echo "  up         - Start services with docker-compose"
	@echo "  down       - Stop docker-compose services"
	@echo "  logs       - View docker-compose logs"
	@echo "  clean      - Clean up Docker images"
	@echo "  help       - Show this help message"

.PHONY: build build-tag push push-tag deploy dev run-docker up down logs clean help
