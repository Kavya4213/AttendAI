from locust import HttpUser, task, between


class AttendAIUser(HttpUser):

    wait_time = between(1, 3)

    @task(3)
    def login_page(self):

        self.client.get(
            "/attendance/login/",
            name="Login page"
        )

    @task(1)
    def protected_dashboard(self):

        with self.client.get(
            "/attendance/dashboard/",
            allow_redirects=False,
            catch_response=True,
            name="Unauthorized dashboard request"
        ) as response:

            if response.status_code != 302:
                response.failure(
                    "Expected authentication redirect"
                )