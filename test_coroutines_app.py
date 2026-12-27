import json
import os
import unittest
from unittest.mock import patch

import httpx

from client import check_api_health, get_api_base_url, make_login_request


class CoroutinesClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_health_json_success(self):
        transport = httpx.MockTransport(
            lambda req: httpx.Response(200, json={"status": "ok"})
        )
        res = await check_api_health(base_url="http://test.local", transport=transport)
        self.assertEqual(res["kotlin_result"], "Result.Success")
        self.assertEqual(res["http_status"], 200)
        self.assertEqual(res["data"], {"status": "ok"})

    async def test_health_plain_text_success(self):
        transport = httpx.MockTransport(
            lambda req: httpx.Response(
                200, text="healthy", headers={"content-type": "text/plain"}
            )
        )
        res = await check_api_health(base_url="http://test.local", transport=transport)
        self.assertEqual(res["kotlin_result"], "Result.Success")
        self.assertEqual(res["data"], "healthy")

    async def test_health_network_error(self):
        def handler(req):
            raise httpx.ConnectError("connection refused", request=req)

        res = await check_api_health(
            base_url="http://test.local", transport=httpx.MockTransport(handler)
        )
        self.assertEqual(res["kotlin_result"], "Result.Error")
        self.assertEqual(res["exception"], "ConnectError")

    async def test_health_http_error_is_not_success(self):
        transport = httpx.MockTransport(
            lambda req: httpx.Response(503, json={"status": "down"})
        )
        res = await check_api_health(base_url="http://test.local", transport=transport)
        self.assertEqual(res["kotlin_result"], "Result.Error")
        self.assertEqual(res["http_status"], 503)
        self.assertEqual(res["data"], {"status": "down"})

    async def test_health_invalid_json_does_not_raise(self):
        transport = httpx.MockTransport(
            lambda req: httpx.Response(
                200, content=b"not-json", headers={"content-type": "application/json"}
            )
        )
        res = await check_api_health(base_url="http://test.local", transport=transport)
        self.assertEqual(res["kotlin_result"], "Result.Success")
        self.assertEqual(res["data"], "not-json")

    async def test_health_json_content_type_is_case_insensitive(self):
        transport = httpx.MockTransport(
            lambda req: httpx.Response(
                200,
                content=b'{"status":"ok"}',
                headers={"content-type": "Application/JSON; charset=utf-8"},
            )
        )
        res = await check_api_health(base_url="http://test.local", transport=transport)
        self.assertEqual(res["data"], {"status": "ok"})

    async def test_login_success_redacts_password(self):
        secret = "SuperSecret!999"

        def handler(req):
            body = json.loads(req.content.decode())
            self.assertEqual(body, {"username": "alice", "password": secret})
            return httpx.Response(200, json={"access_token": "tok_123"})

        res = await make_login_request(
            "alice",
            secret,
            base_url="http://test.local",
            transport=httpx.MockTransport(handler),
        )
        self.assertEqual(res["kotlin_result"], "Result.Success(LoginResponse)")
        self.assertEqual(res["http_status"], 200)
        self.assertEqual(res["request"]["password"], "********")
        self.assertNotIn(secret, json.dumps(res))

    async def test_login_http_error_redacts_password(self):
        secret = "WrongPass!456"
        transport = httpx.MockTransport(
            lambda req: httpx.Response(401, json={"detail": "Invalid credentials"})
        )
        res = await make_login_request(
            "alice", secret, base_url="http://test.local", transport=transport
        )
        self.assertEqual(res["kotlin_result"], "Result.Error(HttpException)")
        self.assertEqual(res["http_status"], 401)
        self.assertEqual(res["request"]["password"], "********")
        self.assertNotIn(secret, json.dumps(res))

    async def test_login_io_error_redacts_password(self):
        secret = "OfflinePass!789"

        def handler(req):
            raise httpx.ReadTimeout("timed out", request=req)

        res = await make_login_request(
            "alice",
            secret,
            base_url="http://test.local",
            transport=httpx.MockTransport(handler),
        )
        self.assertEqual(res["kotlin_result"], "Result.Error(IOException)")
        self.assertEqual(res["request"]["password"], "********")
        self.assertNotIn(secret, json.dumps(res))

    async def test_login_redacts_password_echoed_in_response(self):
        secret = "EchoSecret!000"

        def handler(req):
            body = json.loads(req.content.decode())
            return httpx.Response(
                200, json={"access_token": "tok", "password": body["password"]}
            )

        res = await make_login_request(
            "alice",
            secret,
            base_url="http://test.local",
            transport=httpx.MockTransport(handler),
        )
        self.assertEqual(res["response"]["password"], "********")
        self.assertNotIn(secret, json.dumps(res))

    async def test_login_redacts_password_in_validation_error(self):
        secret = "V" * 300
        transport = httpx.MockTransport(
            lambda req: httpx.Response(
                422,
                json={
                    "detail": [
                        {
                            "type": "string_too_long",
                            "loc": ["body", "password"],
                            "msg": "String should have at most 256 characters",
                            "input": secret,
                            "ctx": {"max_length": 256},
                        }
                    ]
                },
            )
        )
        res = await make_login_request(
            "alice", secret, base_url="http://test.local", transport=transport
        )
        self.assertEqual(res["kotlin_result"], "Result.Error(HttpException)")
        self.assertEqual(res["http_status"], 422)
        self.assertEqual(res["error"]["detail"][0]["input"], "********")
        self.assertNotIn(secret, json.dumps(res))

    async def test_login_invalid_json_does_not_raise(self):
        secret = "ParsePass!111"
        transport = httpx.MockTransport(
            lambda req: httpx.Response(
                200, content=b"{bad", headers={"content-type": "application/json"}
            )
        )
        res = await make_login_request(
            "alice", secret, base_url="http://test.local", transport=transport
        )
        self.assertEqual(res["kotlin_result"], "Result.Success(LoginResponse)")
        self.assertEqual(res["response"], {"raw": "{bad"})
        self.assertNotIn(secret, json.dumps(res))

    async def test_login_empty_json_body_does_not_raise(self):
        secret = "EmptyPass!222"
        transport = httpx.MockTransport(
            lambda req: httpx.Response(
                204, content=b"", headers={"content-type": "application/json"}
            )
        )
        res = await make_login_request(
            "alice", secret, base_url="http://test.local", transport=transport
        )
        self.assertEqual(res["http_status"], 204)
        self.assertEqual(res["response"], {"raw": ""})
        self.assertNotIn(secret, json.dumps(res))


class ApiBaseUrlTests(unittest.TestCase):
    def test_strips_trailing_slash(self):
        with patch.dict(os.environ, {"API_BASE_URL": "http://example.local:8000/"}):
            self.assertEqual(get_api_base_url(), "http://example.local:8000")


class GradioAppTests(unittest.TestCase):
    def test_build_demo(self):
        from app import build_demo

        demo = build_demo()
        self.assertEqual(demo.title, "Coroutines LoginRepository UI")


if __name__ == "__main__":
    unittest.main()
