import random
from datetime import datetime

def generate_health_data():
    return {
        "patient_id": "P101",
        "heart_rate": random.randint(60, 100),
        "temperature": round(random.uniform(36.0, 38.5), 1),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
