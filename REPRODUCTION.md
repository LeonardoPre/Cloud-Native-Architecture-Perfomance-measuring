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
```

# Locust Setup
The follwing commads were used to load test using Locust:

Installing Locust:

```bash
pip install locust
```
Running Locust with the web interface with our custom Locustfile:

```bash
locust -f locustfile.py --host http://SHOPIP:SHOPPORT/
```

To run the spike test:
```bash
locust -f locustfile_spike.py --host http://SHOPIP:SHOPPORT/
```

# Locust Setup
As explained in the report we did run four tests. Bleow are the settings used to run the Locust load testing. This can be done via web interfave or cli. We did each test twice one time with out the autscaler enable and a secont time with the HPA atkiv, The resaon for that is that the autoscaling script needs to be run manually. The test results can be found in the folder test_results. <br>

For the Basic Performance Test and the Soak Test we used a maxium amout of user that wouldnt crash any service. <br>

**Vanilla:** <br>
    **Basic Performance Test:** 50 max user with a ramp up of 5 user per second for 10 minutes <br>
    **Soak Test:** 50 max user with a ramp up of 5 user per second for 25 minutes <br>
    **Spike Test:** 50 base user and three spikes of 1000 user with a qiuck ramp up over 5 minutes <br>
    **Stress Test:** 1000 max user with a ramp up of 100 user per second for 10 minutes <br>

For this test we doubled the maxium amout of user for the Basic Performance Test and the Soak test to see how if and extra replica also menas twice the performance. <br>

**With HPA:** <br>
    **Basic Performance Test:** 100 max user with a ramp up of 5 user per second for 10 minutes <br>
    **Soak Test:** 100 max user with a ramp up of 5 user per second for 25 minutes <br>
    **Spike Test:** 50 base user and three spikes of 1000 user with a qiuck ramp up over 5 minutes <br>
    **Stress Test:** 1000 max user with a ramp up of 100 user per second for 10 minutes <br>


# Benchmarking

Our benchmark is designed to evaluate the performance of the application running on AWS EKS.  
All related scripts can be found in the `benchmarking` directory.
