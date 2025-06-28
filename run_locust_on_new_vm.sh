#!/bin/bash

sudo apt install python3-pip
pip3 install locust
export PATH=$HOME/.local/bin:$PATH
locust -V
cd locust
TARGET_HOST=a90fff064710b41498779db35cc115c7-602233532.eu-central-1.elb.amazonaws.com locust -f locustfile.py --headless -u 100 -r 10 --run-time 2h ---csv=pod_placed_no_cache
cd ..