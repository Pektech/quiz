import logging

from flask import Flask, jsonify, request
from jinja2 import ChoiceLoader

from app.yaml_loader import YamlTemplateLoader

app = Flask(__name__)
# templates live in templates.yaml (VUI templates), keep the classic folder too
app.jinja_loader = ChoiceLoader([app.jinja_loader, YamlTemplateLoader(app, "templates.yaml")])

logging.getLogger("ask_sdk_core").setLevel(logging.DEBUG)

from app import alexa  # noqa: E402  (needs `app` to exist first)

from ask_sdk_core.serialize import DefaultSerializer  # noqa: E402

from ask_sdk_model import RequestEnvelope  # noqa: E402

_serializer = DefaultSerializer()


@app.route("/", methods=["POST"])
def alexa_endpoint():
    """HTTP endpoint the Alexa service (or zappa) posts request envelopes to."""
    envelope = _serializer.deserialize(request.data, RequestEnvelope)
    response = alexa.skill.invoke(envelope, context=None)
    return jsonify(_serializer.serialize(response)), 200


@app.route("/pek")
def hello_world():
    return "Hello Pek and Monk"


if __name__ == "__main__":
    app.run()
