from unittest import TestCase
from unittest.mock import patch
import json
import azure.functions as fn
import function_app


class Startup(TestCase):
    def test_startup_error_is_sanitised(self):
        req = fn.HttpRequest("GET", "https://localhost/health", headers={}, params={},
                             route_params={"path":"health"}, body=b"")
        failure = ModuleNotFoundError("private diagnostic", name="duckdb")
        with patch.object(function_app, "gateway", side_effect=failure), self.assertLogs(level="ERROR"):
            response = function_app.notebook(req, None)
        self.assertEqual(response.status_code, 503)
        content = json.loads(response.get_body())
        self.assertEqual(content["dependency"], "duckdb")
        self.assertNotIn("private diagnostic", str(content))
