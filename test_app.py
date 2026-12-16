import json
import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app import app


class AskTests(unittest.TestCase):
    def setUp(self):
        env = {"BASE_URL": "http://llm.test/v1/", "API_KEY": "test-key", "MODEL": "qwen"}
        self.enterContext(patch.dict(os.environ, env))
        self.client = self.enterContext(TestClient(app))
        self.send = self.enterContext(patch.object(app.state.client, "send"))
        self.body = {"query": "почему трава зелёная"}

    def test_chat_completions(self):
        answer = "Из-за хлорофилла."
        data = {"choices": [{"message": {"content": answer}}]}

        async def respond(request, **kwargs):
            self.assertEqual(request.method, "POST")
            self.assertEqual(str(request.url), "http://llm.test/v1/chat/completions")
            self.assertEqual(request.headers["Authorization"], "Bearer test-key")
            self.assertEqual(json.loads(request.content), {
                "model": "qwen",
                "messages": [{"role": "user", "content": self.body["query"]}],
            })
            return httpx.Response(200, json=data, request=request)

        self.send.side_effect = respond
        response = self.client.post("/ask", json=self.body)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"answer": answer})

    def test_invalid_queries(self):
        for body in ({}, {"query": 123}, {"query": "  "}, {"query": ""}):
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/ask", json=body).status_code, 422)
        self.send.assert_not_called()

    def test_bad_upstream_response(self):
        for status, data in [(401, {"error": "test-key"}), (200, {"choices": []}), (200, {})]:
            with self.subTest(status=status, data=data):
                self.send.return_value = httpx.Response(
                    status, json=data, request=httpx.Request("POST", "http://llm.test")
                )
                response = self.client.post("/ask", json=self.body)
                self.assertEqual(response.status_code, 502)
                self.assertNotIn("test-key", response.text)

    def test_timeout(self):
        self.send.side_effect = httpx.ReadTimeout("timeout")
        self.assertEqual(self.client.post("/ask", json=self.body).status_code, 504)
