"""Smoke-test the migrated quiz skill through Flask's test client (no deploy)."""
import json
import sys

sys.path.insert(0, ".")

from app import app  # noqa: E402

client = app.test_client()

APPLICATION_ID = "amzn1.ask.skill.test"


def envelope(request, attributes=None, new=True):
    return {
        "version": "1.0",
        "session": {
            "new": new,
            "sessionId": "amzn1.echo-api.session.test",
            "application": {"applicationId": APPLICATION_ID},
            "user": {"userId": "amzn1.ask.account.test"},
            "attributes": attributes or {},
        },
        "context": {
            "System": {"application": {"applicationId": APPLICATION_ID}},
            "AudioPlayer": {},
        },
        "request": request,
    }


def post(env):
    resp = client.post("/", data=json.dumps(env), content_type="application/json")
    assert resp.status_code == 200, resp.data
    return resp.get_json()


def intent(name, slots=None):
    return {
        "type": "IntentRequest",
        "requestId": "req-1",
        "timestamp": "2026-12-22T12:00:00Z",
        "locale": "en-US",
        "intent": {"name": name, "slots": {k: {"name": k, "value": v} for k, v in (slots or {}).items()}},
    }

def launch():
    return {"type": "LaunchRequest", "requestId": "req-0", "timestamp": "2026-12-22T12:00:00Z", "locale": "en-US"}


r = post(envelope(launch()))
speech = r["response"]["outputSpeech"]["ssml"]
print("LAUNCH:", speech[:80].replace("\n", " "), "| end:", r["response"].get("shouldEndSession"))
attrs = r["sessionAttributes"]

r = post(envelope(intent("StartQuiz"), attrs, new=False))
speech = r["response"]["outputSpeech"]["ssml"]
print("START :", speech[:90].replace("\n", " "), "| end:", r["response"].get("shouldEndSession"))
attrs = r["sessionAttributes"]

r = post(envelope(intent("AnswerQuestion", {"user_answer": "2"}), attrs, new=False))
speech = r["response"]["outputSpeech"]["ssml"]
print("ANSWER:", speech[:90].replace("\n", " "), "| end:", r["response"].get("shouldEndSession"))
attrs = r["sessionAttributes"]

r = post(envelope(intent("AMAZON.RepeatIntent"), attrs, new=False))
speech = r["response"]["outputSpeech"]["ssml"]
print("REPEAT:", speech[:70].replace("\n", " "), "| end:", r["response"].get("shouldEndSession"))

r = post(envelope(intent("AMAZON.StopIntent"), attrs, new=False))
print("STOP  :", r["response"]["outputSpeech"]["ssml"], "| end:", r["response"].get("shouldEndSession"))

r = post(envelope(intent("AMAZON.HelpIntent"), {}, new=True))
print("HELP  :", r["response"]["outputSpeech"]["ssml"][:70].replace("\n", " "), "| end:", r["response"].get("shouldEndSession"))

r = post(envelope(intent("AnswerQuestion", {"user_answer": "seven"}), {}, new=True))
print("BAD   :", r["response"]["outputSpeech"]["ssml"][:70].replace("\n", " "))

print("OK")
