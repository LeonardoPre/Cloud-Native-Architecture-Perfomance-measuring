# This script deploys Jaeger and OpenTelemetry Collector in the robot-shop namespace.

# deploy-jaeger.sh
helm upgrade --install jaeger jaegertracing/jaeger \
    --namespace robot-shop \
    --create-namespace \
    --history-max 3 \
    --values jaeger/jaeger.yaml

# deploy OpenTelemetry Collector
helm upgrade --install otel-collector open-telemetry/opentelemetry-collector \
    --namespace robot-shop \
    --values jaeger/otel.yaml \
    --set image.repository="otel/opentelemetry-collector-k8s"

# Wait for the pods to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=jaeger -n robot-shop --timeout=60s
kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=opentelemetry-collector -n robot-shop --timeout=60s

# Port forward Jaeger UI to localhost so it can be accessed from the browser
echo "makes Jeager UI available at http://127.0.0.1:16686"
kubectl port-forward svc/jaeger-query -n robot-shop 16686:16686
