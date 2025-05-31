import os
import math
import random
import logging
from typing import List
from locust import HttpUser, SequentialTaskSet, task, tag, between, LoadTestShape

logger = logging.getLogger(__name__)

ERROR_MODE = os.getenv("ERROR", "0") == "1"

"""
class RampAndHoldShape(LoadTestShape):
    STEP_USERS   = int(os.getenv("STEP_USERS", 100))
    STEP_TIME    = int(os.getenv("STEP_TIME", 10))
    TARGET_USERS = int(os.getenv("TARGET_USERS", 1_000))
    HOLD_TIME    = int(os.getenv("HOLD_TIME", 600))

    SPAWN_RATE = STEP_USERS

    def tick(self):
        run_time = self.get_run_time()

        ramp_steps = math.ceil(self.TARGET_USERS / self.STEP_USERS)
        ramp_duration = ramp_steps * self.STEP_TIME

        if run_time < ramp_duration:
            current_step = math.floor(run_time / self.STEP_TIME) + 1
            users = min(current_step * self.STEP_USERS, self.TARGET_USERS)
            return users, self.SPAWN_RATE

        if run_time < ramp_duration + self.HOLD_TIME:
            return self.TARGET_USERS, 0

        return None
"""

class Browse(SequentialTaskSet):
    @tag("browse", "smoke")
    @task(3)
    def home(self):
        self.client.get("/", name="/")

    @tag("browse")
    @task(2)
    def list_categories(self):
        self.client.get("/api/catalogue/categories", name="/api/catalogue/categories")

    @tag("browse")
    @task(5)
    def list_products(self):
        page = random.randint(1, 10)
        self.client.get(f"/api/catalogue/products?page={page}&size=12", name="/api/catalogue/products")

    @tag("browse")
    @task(2)
    def view_product(self):
        sku = random.choice(self.user.SKUS)
        self.client.get(f"/api/catalogue/product/{sku}", name="/api/catalogue/product/:sku")
        self.client.get(f"/api/ratings/api/fetch/{sku}", name="/api/ratings/api/fetch/:sku")


class Shopper(SequentialTaskSet):
    def on_start(self):
        self.uuid = self.client.get("/api/user/uniqueid", name="/api/user/uniqueid").json()["uuid"]

    @tag("cart")
    @task(4)
    def add_items(self):
        for _ in range(random.randint(1, 10)):
            sku = random.choice(self.user.SKUS)
            qty = random.randint(1, 10)
            self.client.get(f"/api/cart/add/{self.uuid}/{sku}/{qty}", name="/api/cart/add/:uuid/:sku/:qty")

    @tag("cart")
    @task(1)
    def update_random_item(self):
        cart = self.client.get(f"/api/cart/cart/{self.uuid}", name="/api/cart/cart/:uuid").json()
        if cart.get("items"):
            item = random.choice(cart["items"])
            self.client.get(f"/api/cart/update/{self.uuid}/{item['sku']}/2", name="/api/cart/update/:uuid/:sku/2")

    @tag("rating")
    @task(1)
    def rate_random(self):
        sku = random.choice(self.user.SKUS)
        score = random.randint(1, 5)
        self.client.put(f"/api/ratings/api/rate/{sku}/{score}", name="/api/ratings/api/rate/:sku/:score")

    @tag("shipping")
    @task(1)
    def choose_shipping(self):
        codes = self.client.get("/api/shipping/codes", name="/api/shipping/codes").json()
        code = random.choice(codes)
        cities = self.client.get(f"/api/shipping/cities/{code['code']}", name="/api/shipping/cities/:code").json()
        city = random.choice(cities)
        self.shipping = self.client.get(f"/api/shipping/calc/{city['uuid']}", name="/api/shipping/calc/:city_uuid").json()
        self.shipping["location"] = f"{code['name']} {city['name']}"

    @tag("checkout")
    @task(1)
    def checkout(self):
        self.client.post(f"/api/shipping/confirm/{self.uuid}", json=getattr(self, "shipping", {}), name="/api/shipping/confirm/:uuid")
        cart = self.client.get(f"/api/cart/cart/{self.uuid}", name="/api/cart/cart/:uuid").json()
        self.client.post(f"/api/payment/pay/{self.uuid}", json=cart, name="/api/payment/pay/:uuid")


class ErrorInjection(SequentialTaskSet):
    @tag("error")
    @task
    def bogus_payment(self):
        if ERROR_MODE:
            self.client.post("/api/payment/pay/partner-57", json={"total": 0, "tax": 0}, name="/api/payment/pay/partner-57")


class HybridShopUser(HttpUser):
    host = os.getenv("TARGET_HOST", "http://127.0.0.1:35365")
    wait_time = between(1, 5)

    tasks = {Browse: 7, Shopper: 3}
    if ERROR_MODE:
        tasks[ErrorInjection] = 1

    SKUS: List[str] = []

    def on_start(self):
        self._discover_skus()

    def _discover_skus(self):
        if HybridShopUser.SKUS:
            return
        res = self.client.get("/api/catalogue/products?page=1&size=500", name="/api/catalogue/products (discover)")
        HybridShopUser.SKUS = [p["sku"] for p in res.json()]
        logger.info("Discovered %d SKUs", len(HybridShopUser.SKUS))
