# Performance_Measuring

## Prometheus Setup

### Option 1: Shell Script

Make sure there is no monitoring namespace before running the script. Then run the script from the root of the repository:

```bash
./start_prometheus.sh servicemonitors/ prometheus-rbac.yaml
```

### Option 2: Manual Setup

Once the Robot Shop is running you can set up Prometheus to scrape the metrics from the Robot Shop. For this you need to add the helm repo to another namespace:

1. Create a namespace for monitoring:

```bash
kubectl create namespace monitoring
```

2. Add the Prometheus Helm repository and update it:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts -n monitoring
helm repo update
```

Then you can install the Prometheus stack in the `monitoring` namespace

```bash
helm install prometheus prometheus-community/kube-prometheus-stack -n monitoring
```

3. After the installation is complete, you can check the status of the Prometheus pods:

```bash
kubectl get pods -n monitoring
```

4. To monitor you need to add the service monitors. You can do this by applying the servicemonitor yaml files in the service-monitoring directory:

```bash
kubectl apply -f servicemonitors/ -n monitoring
```

## Accessing Prometheus and Grafana

1. You can now access the Prometheus UI by port-forwarding the Prometheus server service:

```bash
kubectl port-forward svc/prometheus-kube-prometheus-prometheus -n monitoring 9090:9090
```

2. To use Grafana for visualization, you can port-forward the Grafana service:

```bash
kubectl port-forward svc/prometheus-grafana 3000:80 -n monitoring
```

You will then get prompted for a username and password. The default credentials are:

```
user: admin
password: prom-operator
```

# Jaeger Setup

The following script deploys an OpenTelemetry Collector and Jaeger into the `robot-shop` namespace.

```bash
./deploy-jaeger.sh