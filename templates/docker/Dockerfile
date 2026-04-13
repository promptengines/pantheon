# =============================================================================
# Pantheon — Dockerfile Template for Hermes Deity Sandboxing
# =============================================================================
# This Dockerfile provides the base environment for Hermes agent terminals.
# It includes Python, Node.js, and common development tools.
#
# Build:
#   docker build -t pantheon-deity-sandbox -f templates/docker/Dockerfile templates/docker/
#
# Usage:
#   Set TERMINAL_DOCKER_IMAGE in your .env to the built image name,
#   or use the default image (nikolaik/python-nodejs:python3.11-nodejs20).
# =============================================================================

FROM nikolaik/python-nodejs:python3.11-nodejs20

# Install common CLI tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    wget \
    jq \
    ripgrep \
    && rm -rf /var/lib/apt/lists/*

# Install Python utilities
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
    pytest \
    httpx \
    python-dotenv

# Install global npm tools
RUN npm install -g \
    qmd

# Set working directory (matches Hermes terminal.cwd)
WORKDIR /project

# Default command
CMD ["/bin/bash"]
