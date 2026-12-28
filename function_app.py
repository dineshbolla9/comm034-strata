"""Declare both triggers before importing storage or the analytics engine."""
import json
import logging
import os
from functools import lru_cache

import azure.functions as fn

app = fn.FunctionApp(http_auth_level=fn.AuthLevel.ANONYMOUS)


@lru_cache(maxsize=1)
def store():
    from storage import FieldStore
    return FieldStore(os.environ["STRATA_STORE"], os.environ["STRATA_WRITER"])


@lru_cache(maxsize=1)
def gateway():
    from web import app_for
    return fn.WsgiMiddleware(app_for(store()).wsgi_app)


@app.route(route="{*path}", methods=["GET", "POST"])
def notebook(req: fn.HttpRequest, context: fn.Context):
    try:
        return gateway().handle(req, context)
    except Exception as exc:
        # Never send exception text, credentials or an uploaded filename to the browser.
        kind = type(exc).__name__
        problem = {"error": "Field service unavailable.", "kind": kind}
        if isinstance(exc, ImportError) and exc.name in {
            "duckdb", "_duckdb", "azure", "azure.data.tables", "azure.storage.blob",
            "azure.identity", "flask", "survey", "reading", "storage", "web", "indexer"
        }:
            problem["dependency"] = exc.name
        logging.error("Request failed during application startup or execution (%s)", kind)
        return fn.HttpResponse(json.dumps(problem), status_code=503, mimetype="application/json")


@app.timer_trigger(arg_name="pulse", schedule="%STRATA_CRON%", use_monitor=True)
def survey_tick(pulse: fn.TimerRequest):
    from survey import publish
    publish(store(), "Azure timer")
