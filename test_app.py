import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app as campus


class CampusMeshTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.db_patch = patch.object(
            campus,
            "DATABASE",
            Path(self.temp.name) / "test.db"
        )
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)

        campus.app.config["TESTING"] = True
        campus.create_table()
        self.client = campus.app.test_client()

    def test_home(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_student_profile(self):
        response = self.client.post("/students", json={
            "name": "Sachin",
            "teach": "Python",
            "learn": "Java"
        })
        self.assertEqual(response.status_code, 200)

        students = self.client.get("/students").get_json()
        self.assertEqual(students[0]["name"], "Sachin")

    def test_help_request(self):
        response = self.client.post("/help", json={
            "name": "Sachin",
            "topic": "DBMS doubt"
        })
        self.assertEqual(response.status_code, 200)

        requests = self.client.get("/help").get_json()
        self.assertEqual(requests[0]["topic"], "DBMS doubt")

    def test_borrow_and_return(self):
        self.client.post("/resources", json={
            "name": "Sachin",
            "item": "Calculator"
        })

        resource = self.client.get("/resources").get_json()[0]

        response = self.client.post("/borrow", json={
            "resource_id": resource["id"],
            "borrower": "Arun"
        })
        self.assertEqual(response.status_code, 200)

        borrow = self.client.get("/borrow").get_json()[0]

        response = self.client.post(
            f"/borrow/{borrow['id']}",
            json={"action": "Accept"}
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            f"/borrow/{borrow['id']}",
            json={"action": "Return"}
        )
        self.assertEqual(response.status_code, 200)

        resource = self.client.get("/resources").get_json()[0]
        self.assertEqual(resource["status"], "Available")

    def test_event_join(self):
        response = self.client.post("/events", json={
            "title": "College Hackathon",
            "organizer": "Coding Club",
            "event_date": "2027-03-15",
            "venue": "Seminar Hall"
        })
        self.assertEqual(response.status_code, 200)

        event = self.client.get("/events").get_json()[0]

        response = self.client.post(
            f"/events/{event['id']}/join",
            json={"name": "Arun"}
        )
        self.assertEqual(response.status_code, 200)

        event = self.client.get("/events").get_json()[0]
        self.assertEqual(event["joined_count"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)