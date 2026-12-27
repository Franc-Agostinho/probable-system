PYTHON_VERSION ?=

ifndef PYTHON_VERSION
PYTHON_VERSION := $(shell cat .python-version | tr -d '\n\r')
$(info PYTHON_VERSION is not set. USING PYTHON_VERSION from .python-version: $(PYTHON_VERSION))
endif

IMAGE_LOCAL := "$(notdir $(CURDIR)):local"

.PHONY: check build-test-locally run-docker-locally list-images clean-images

# Run the same checks as CI (.github/workflows/ci.yaml)
check:
	uv run --no-sync black --check src unit_tests
	uv run --no-sync ruff check src unit_tests
	uv run --no-sync mypy src
	uv run --no-sync pytest --cov=src --cov-report=term

# Build Docker image locally (no push) — for testing
build-test-locally:
	docker buildx build \
	    --file Dockerfile \
	    --build-arg PYTHON_VERSION=$(PYTHON_VERSION) \
	    --tag $(IMAGE_LOCAL) .
	@echo "Built $(IMAGE_LOCAL) — run with: make run-docker-locally"

# Run the locally built image (default command is a logger smoke test)
run-docker-locally:
	docker run --rm -i -t $(IMAGE_LOCAL)

# List local Docker images for this project
list-images:
	@docker images --filter reference=$(IMAGE_LOCAL) --format "{{.Repository}}:{{.Tag}}"

# Remove local Docker images for this project
clean-images:
	@docker images --filter reference=$(IMAGE_LOCAL) --format "{{.Repository}}:{{.Tag}}" | xargs -r docker rmi
