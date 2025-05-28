#!/bin/bash

service_monitors_dir="$1"

if [ -z "$service_monitors_dir" ]; then
    echo "Usage: $0 <path_to_service_monitors_directory>"
    exit 1
fi

# Check if the namespace "monitoring" exists
if kubectl get namespace monitoring >/dev/null 2>&1; then
    echo "Namespace 'monitoring' already exists."
    exit 1
else
    kubectl create namespace monitoring
fi

echo "Adding Helm repository for Prometheus..."
# Install Prometheus using Helm
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts -n monitoring
helm repo update

echo "Installing Prometheus in the 'monitoring' namespace..."
helm install prometheus prometheus-community/kube-prometheus-stack -n monitoring

echo "Waiting for Prometheus to be ready..."
kubectl wait --for=condition=available --timeout=600s deployment/prometheus-kube-state-metrics -n monitoring
kubectl wait --for=condition=available --timeout=600s deployment/prometheus-kube-prometheus-operator  -n monitoring
kubectl wait --for=condition=available --timeout=600s deployment/prometheus-grafana  -n monitoring
echo "Prometheus is now ready."

echo "Applying ServiceMonitors from $service_monitors_dir..."
kubectl apply -f "$service_monitors_dir" -n monitoring

echo "Applying RBAC for Prometheus..."
kubectl apply -f prometheus-rbac.yaml

echo "Prometheus setup completed successfully!"
echo "To port forward Prometheus and Grafana check the README.md file."