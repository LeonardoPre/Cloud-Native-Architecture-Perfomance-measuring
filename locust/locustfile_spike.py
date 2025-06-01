import os, math, random, logging
from typing import List
from locust import HttpUser, SequentialTaskSet, task, tag, between, LoadTestShape

logger = logging.getLogger(__name__)

ERROR_MODE = os.getenv("ERROR", "0") == "1"

class SpikeShape(LoadTestShape):
    WARM_USERS = int(os.getenv("SPIKE_WARM_USERS", 50))
    SPIKE_USERS = int(os.getenv("SPIKE_USERS", 1000))
    WARM_TIME = int(os.getenv("SPIKE_WARM_TIME", 30))
    SPIKE_LENGTH = int(os.getenv("SPIKE_LENGTH", 30))
    COOL_TIME = int(os.getenv("SPIKE_COOLDOWN_TIME", 60))
    SPAWN_RATE = int(os.getenv("SPIKE_SPAWN_RATE", 500))
    def tick(self):
        t = self.get_run_time()
        W = self.WARM_TIME
        S = self.SPIKE_LENGTH
        C = self.COOL_TIME
        if t < W:
            return self.WARM_USERS, self.WARM_USERS
        elif t < W + S:
            return self.SPIKE_USERS, self.SPAWN_RATE
        elif t < W + S + C:
            return self.WARM_USERS, self.SPAWN_RATE
        elif t < W + S + C + S:
            return self.SPIKE_USERS, self.SPAWN_RATE
        elif t < W + 2*S + 2*C:
            return self.WARM_USERS, self.SPAWN_RATE
        elif t < W + 2*S + 2*C + S:
            return self.SPIKE_USERS, self.SPAWN_RATE
        elif t < W + 3*S + 3*C:
            return self.WARM_USERS, self.SPAWN_RATE
        return None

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
        if not HybridShopUser.SKUS:
            res = self.client.get("/api/catalogue/products?page=1&size=500", name="/api/catalogue/products (discover)")
            HybridShopUser.SKUS = [p["sku"] for p in res.json()]
            logger.info("Discovered %d SKUs", len(HybridShopUser.SKUS))
