import os, math, random, logging
from typing import List
from locust import HttpUser, SequentialTaskSet, task, tag, between, LoadTestShape, events
import csv
import time

logger = logging.getLogger(__name__)

ERROR_MODE = os.getenv("ERROR", "0") == "1"

response_log = []

@events.request.add_listener
def log_request(request_type, name, response_time, response_length, exception, context, start_time, url, **kwargs):
    if exception is None:
        response_log.append({
            "timestamp": time.time(),
            "request_type": request_type,
            "name": name,
            "response_time": response_time,
            "response_length": response_length,
            "exception": None,
            "success": True
        })
    else:
        response_log.append({
            "timestamp": time.time(),
            "request_type": request_type,
            "name": name,
            "response_time": response_time,
            "response_length": None,
            "exception": str(exception),
            "success": False
        })



@events.quitting.add_listener
def save_log(environment, **kwargs):
    if not response_log:
        return

    prefix = os.getenv("CSV")
    filename = f"{prefix}_responses.csv" if prefix else "responses.csv"

    keys = response_log[0].keys()
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(response_log)
    print(f"Saved {len(response_log)} responses to {filename}")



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

        sku = random.choice(HybridShopUser.SKUS)
        self.client.get(f"/api/catalogue/product/{sku}", name="/api/catalogue/product/:sku")
        self.client.get(f"/api/ratings/api/fetch/{sku}", name="/api/ratings/api/fetch/:sku")


class Shopper(SequentialTaskSet):
    def on_start(self):
        self.go_on = False
        response = self.client.get("/api/user/uniqueid", name="/api/user/uniqueid")
        if response.status_code >=400:
            return
        try:
            content = response.json()
            self.uuid = content["uuid"]
        except ValueError as e:
            print(f"get {e} for Shopper /api/user/uniqueid")
            self.go_on = False
        self.go_on = True
            


    @tag("cart")
    @task(4)
    def add_items(self):
        if self.go_on:
            for _ in range(random.randint(1, 10)):
                qty = 0
                trys = 1000
                while qty == 0 and trys > 0:

                    sku = random.choice(HybridShopUser.SKUS)
                    qty = random.randint(0, HybridShopUser.SKU_STOCK[sku])
                    trys-=1
                response = self.client.get(f"/api/cart/add/{self.uuid}/{sku}/{qty}", name="/api/cart/add/:uuid/:sku/:qty")
                if response.status_code >= 400:
                    self.go_on = False


    @tag("cart")
    @task(1)
    def update_random_item(self):
        if self.go_on:
            response = self.client.get(f"/api/cart/cart/{self.uuid}", name="/api/cart/cart/:uuid")
            if response.status_code >=400:
                self.go_on = False
                return
            
            try:
                cart = response.json()
            except ValueError as e:
                print(f"get {e} for Shopper /api/cart/cart/:uuid")
                self.go_on = False
                return
            
            if cart.get("items"):
                item = random.choice(cart["items"])
                response = self.client.get(f"/api/cart/update/{self.uuid}/{item['sku']}/2", name="/api/cart/update/:uuid/:sku/2")
                if response.status_code >=400:
                    self.go_on = False
                    return

    @tag("rating")
    @task(1)
    def rate_random(self):
        if self.go_on:
            sku = random.choice(HybridShopUser.SKUS)
            score = random.randint(1, 5)
            response = self.client.put(f"/api/ratings/api/rate/{sku}/{score}", name="/api/ratings/api/rate/:sku/:score")
            if response.status_code >= 400:
                self.go_on = False
                return
            

    @tag("shipping")
    @task(1)
    def choose_shipping(self):
        if self.go_on:
            response = self.client.get("/api/shipping/codes", name="/api/shipping/codes")
            if response.status_code >= 400:
                self.go_on = False
                return
            try:
                codes = response.json()
            except ValueError as e:
                print(f"get {e} for Shopper from /api/shipping/codes")
                print(f"response was {response}")
                self.go_on = False
                return

            code = random.choice(codes)
            response = self.client.get(f"/api/shipping/cities/{code['code']}", name="/api/shipping/cities/:code")
            if response.status_code >= 400:
                self.go_on = False
                return
            try:
                cities = response.json()
            except ValueError as e:
                print(f"get {e} for Shopper from /api/shipping/cities/:code")
                print(f"response was {response}")
                self.go_on = False
                return
            city = random.choice(cities)
            response = self.client.get(f"/api/shipping/calc/{city['uuid']}", name="/api/shipping/calc/:city_uuid")
            if response.status_code >= 400:
                self.go_on = False
                return
            try:
                self.shipping = response.json()
            except ValueError as e:
                print(f"get {e} for Shopper from /api/shipping/calc/:city_uuid")
                self.go_on = False
                return
            self.shipping["location"] = f"{code['name']} {city['name']}"

    @tag("checkout")
    @task(1)
    def checkout(self):
        if self.go_on:
            
            response = self.client.post(f"/api/shipping/confirm/{self.uuid}", json=getattr(self, "shipping", {}), name="/api/shipping/confirm/:uuid")
            if response.status_code >= 400:
                print(f"response of /api/shipping/confirm/:uuid : {response}")
                self.go_on = False
                return
            
            response = self.client.get(f"/api/cart/cart/{self.uuid}", name="/api/cart/cart/:uuid")
            if response.status_code >= 400:
                print(f"response of /api/cart/cart/:uuid : {response}")
                self.go_on = False
                return

            try:
                cart = response.json()
            except ValueError as e:
                print(f"get {e} for Shopper from /api/cart/cart/:uuid")
                self.go_on = False

            response = self.client.post(f"/api/payment/pay/{self.uuid}", json=cart, name="/api/payment/pay/:uuid")
            if response.status_code >= 400:
                self.go_on = False
                return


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
        tasks[ErrorInjection] = 0

    SKUS: List[str] = []

    def on_start(self):
        self._discover_skus()

    def _discover_skus(self):
        if HybridShopUser.SKUS:
            return
        res = self.client.get("/api/catalogue/products?page=1&size=500", name="/api/catalogue/products (discover)")

        data = res.json()
        HybridShopUser.SKUS = [p["sku"] for p in data]
        HybridShopUser.SKU_STOCK = {p["sku"]: p["instock"] for p in data}
        logger.info("Discovered %d SKUs", len(HybridShopUser.SKUS))
            
