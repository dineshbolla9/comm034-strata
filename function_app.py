import os
import azure.functions as fn
from storage import FieldStore
from web import app_for
from survey import publish

store = FieldStore(os.environ["STRATA_STORE"], os.environ["STRATA_WRITER"])
bridge = fn.WsgiMiddleware(app_for(store).wsgi_app)
app = fn.FunctionApp(http_auth_level=fn.AuthLevel.ANONYMOUS)


@app.route(route="{*path}", methods=["GET","POST"])
def notebook(req: fn.HttpRequest, context: fn.Context):
    return bridge.handle(req,context)


@app.timer_trigger(arg_name="pulse", schedule="%STRATA_CRON%", use_monitor=True)
def survey_tick(pulse: fn.TimerRequest):
    publish(store, "Azure timer")
