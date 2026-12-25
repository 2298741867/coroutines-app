import json
import unittest

import httpx
from client import check_api_health, make_login_request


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
            lambda req: httpx.Response(200, text="healthy", headers={"content-type": "text/plain"})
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

    async def test_login_success_redacts_password(self):
        secret = "SuperSecret!999"

        def handler(req):
            body = json.loads(req.content.decode())
            self.assertEqual(body, {"username": "alice", "password": secret})
            return httpx.Response(200, json={"access_token": "tok_123"})

        res = await make_login_request(
            "alice", secret, base_url="http://test.local", transport=httpx.MockTransport(handler)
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
            "alice", secret, base_url="http://test.local", transport=httpx.MockTransport(handler)
        )
        self.assertEqual(res["kotlin_result"], "Result.Error(IOException)")
        self.assertEqual(res["request"]["password"], "********")
        self.assertNotIn(secret, json.dumps(res))


if __name__ == "__main__":
    unittest.main()
