
from locust import HttpUser, task, between


class LoanApplicationUser(HttpUser):

    wait_time = between(1, 3)

    def on_start(self):
        self.client.headers.update({
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwicm9sZSI6ImFwcGxpY2FudCIsInR5cGUiOiJhY2Nlc3MiLCJleHAiOjE3OTYwNDY1ODB9.jSy7kuPFWtlb3UnPSGsBmDJexsXDGjRQJfL7qy9aA-s"
        })

    @task(3)
    def get_loan_applications(self):
        self.client.get(
            "/api/v1/loan-applications/",
            name="Get Loan Applications"
        )

    @task(1)
    def get_profile(self):
        self.client.get(
            "/api/v1/loan-applications/profile",
            name="Get Profile"
        )
