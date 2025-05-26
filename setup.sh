#!/bin/bash
set -e


REPO_URL="git@git.tu-berlin.de:cnae_group_9/robot_shop_sue.git"

if [ -z "$1" ]; then
    REPO_DIR="robot-shop"
else
    REPO_DIR="$1"
fi


# Check if Minikube is running
echo "Checking if Minikube is running..."
if minikube status >/dev/null 2>&1; then
    echo "Minikube is already running."
    echo "To stop Minikube, run: minikube stop and to delete it, run: minikube delete"
    exit 0
else
    echo "Starting Minikube..."
    minikube start
fi

# Clone the repository
echo "Checking if the repository already exists..."
if [ -d "$REPO_DIR" ]; then
    echo "Repository already exists at $REPO_DIR."
else
    echo "Cloning the repository from $REPO_URL..."
    git clone "$REPO_URL" "$REPO_DIR"
fi

# Set up Docker environment for Minikube
echo "Configuring Docker environment for Minikube..."
eval "$(minikube -p minikube docker-env)"

# Build Docker images
echo "Building Docker images from $REPO_DIR..."
docker compose -f "$REPO_DIR/docker-compose.yaml" build

# Install Helm chart
echo "Installing Helm chart for robot-shop..."
helm install robot-shop "$REPO_DIR/K8s/helm" --namespace robot-shop --create-namespace

# Expose the web service
echo "Exposing the web service in Minikube with: "
echo "minikube service web -n robot-shop &"

echo "Setup completed successfully!"
