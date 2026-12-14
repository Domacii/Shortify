from locust import HttpUser, task, between


class ShortifyUser(HttpUser):
    wait_time = between(0.1, 0.5)
    short_paths = []

    def on_start(self):
        self.create_short_url()

    @task(1)
    def create_short_url(self):
        response = self.client.post(
            "/Shortify",
            json={"website": "https://example.com/some/very/long/path"}
        )
        if response.status_code == 200:
            short_url = response.json().get("short_url", "")
            code = short_url.rstrip("/").split("/")[-1]
            if code:
                self.short_paths.append(code)

    @task(5)
    def open_short_url(self):
        if not self.short_paths:
            return
        code = self.short_paths[-1]
        with self.client.get(
            f"/{code}",
            name="/{short_code}",
            allow_redirects=False,
            catch_response=True
        ) as response:
            if response.status_code == 307:
                response.success()
            else:
                response.failure(f"Очікувався 307, отримано {response.status_code}")

    #locust -f test.py --host http://127.0.0.1:8000