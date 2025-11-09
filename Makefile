DEFAULT_GOAL := build

build:
	docker build . -t auth_service 
dev: 
	uv run uvicorn app.main:app --port 5000 --reload
