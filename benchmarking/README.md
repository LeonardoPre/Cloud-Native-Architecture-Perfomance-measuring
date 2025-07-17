# Install Metrics Server on the Cluster

Install the Metrics Server in your EKS cluster with:

```bash
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

# Run Benchmark

Before running, update the TARGET_HOST in `run_benchmark.sh`.  
This script is designed to benchmark the EKS cluster.
Then run:

```bash
./run_benchmark.sh
```