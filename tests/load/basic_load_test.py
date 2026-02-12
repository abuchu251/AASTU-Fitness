"""
Basic load test for fitness platform services.
Run with: locust -f tests/load/basic_load_test.py --host=http://localhost:8010
"""
from locust import HttpUser, task, between
import random


class WorkoutUser(HttpUser):
    """Simulates a user submitting workouts."""
    wait_time = between(1, 3)  # Wait 1-3 seconds between requests
    
    def on_start(self):
        """Called when a user starts. Login to get token."""
        # Register and login
        email = f"loadtest_{random.randint(1000, 9999)}@example.com"
        password = "LoadTest123!"
        
        # Register
        self.client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": password,
                "name": "Load Test User",
                "role": "employee"
            }
        )
        
        # Login
        response = self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password}
        )
        
        if response.status_code == 200:
            self.token = response.json()["access_token"]
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            self.token = None
            self.headers = {}
    
    @task(3)
    def submit_workout(self):
        """Submit a workout (most common action)."""
        if not self.token:
            return
        
        workout_types = ["running", "cycling", "swimming", "weightlifting", "yoga"]
        workout_data = {
            "activity_type": random.choice(workout_types),
            "duration_minutes": random.randint(15, 120),
            "distance_km": round(random.uniform(1.0, 20.0), 2),
            "calories_burned": random.randint(100, 800),
            "notes": "Load test workout"
        }
        
        self.client.post(
            "/api/workouts/submit",
            json=workout_data,
            headers=self.headers
        )
    
    @task(1)
    def get_workouts(self):
        """Get user's workouts."""
        if not self.token:
            return
        
        self.client.get(
            "/api/workouts",
            headers=self.headers
        )
    
    @task(1)
    def get_leaderboard(self):
        """Get leaderboard."""
        self.client.get("/api/v1/leaderboard/top?n=10")
    
    @task(1)
    def health_check(self):
        """Health check."""
        self.client.get("/health")


class AuthUser(HttpUser):
    """Simulates authentication requests."""
    wait_time = between(2, 5)
    
    @task(2)
    def login(self):
        """Login request."""
        self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            }
        )
    
    @task(1)
    def register(self):
        """Registration request."""
        email = f"loadtest_{random.randint(10000, 99999)}@example.com"
        self.client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "LoadTest123!",
                "name": "Load Test User",
                "role": "employee"
            }
        )

