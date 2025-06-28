#!/bin/bash

sudo apt install python3-pip
pip3 install locust
export PATH=$HOME/.local/bin:$PATH
locust -V
cd locust
TARGET_HOST=http://ad83ca206f51844318b0b430f444ce8a-285921892.eu-central-1.elb.amazonaws.com:8080 locust -f locustfile_elias.py --headless -u 200 -r 10 --run-time 2h --csv=pod_placed_no_cache
cd ..