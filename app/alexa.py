"""Alexa skill handlers built on the official ask-sdk (ask-sdk-core).

Replaces the abandoned flask-ask package, which pinned Flask to 1.1.1 and
dragged in a decade-old cryptography. Behaviour is kept the same as the
original handlers, quirks included.
"""
import logging
from random import randrange

from flask import render_template

from ask_sdk_core.dispatch_components import (
    AbstractExceptionHandler,
    AbstractRequestHandler,
)
from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_core.utils import is_intent_name, is_request_type
from ask_sdk_model.ui import SimpleCard

from app.data import data
from app.mechanics import create_questions_list, populate_round_answers

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

CARD_TITLE = "Legends Quiz"


def _session(handler_input):
    return handler_input.attributes_manager.session_attributes


def _speak(handler_input, speech, reprompt=None, end_session=False):
    builder = handler_input.response_builder
    builder.speak(speech).set_card(SimpleCard(CARD_TITLE, speech))
    if reprompt:
        builder.ask(reprompt)
    elif end_session:
        builder.set_should_end_session(True)
    return builder.response


def ask_question(handler_input):
    """Compose the next question with four shuffled answers (original logic)."""
    session = _session(handler_input)
    current_question_index = session["CURRENT_Q_INDEX"]
    answer_count = session["ANSWER_COUNT"]
    questions = session["Q_List"]
    correct_answer_index = randrange(0, answer_count)
    round_answers = populate_round_answers(
        questions[current_question_index], current_question_index, correct_answer_index
    )
    correct_answer_text = round_answers[correct_answer_index]
    current_question = list(questions[current_question_index].keys())
    current_question_text = current_question[0]
    outtext = "Question : " + current_question_text + "  "

    index = 0
    for ans_text in round_answers:
        outtext += str(index + 1) + ". " + ans_text + " . "
        index += 1
        if index == answer_count:
            break
    session["CORRECT_ANSWER_INDEX"] = correct_answer_index
    logger.debug("%s %s", correct_answer_index, correct_answer_text)
    return outtext


class LaunchRequestHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input):
        session = _session(handler_input)
        output = render_template("welcome")
        session["GAME_RUNNING"] = 0
        session["SCORE"] = 0
        session["last_speech"] = output
        session["Q_List"] = create_questions_list(data)
        session["CURRENT_Q_INDEX"] = 0
        session["ANSWER_COUNT"] = 4
        return _speak(handler_input, output, reprompt=session["last_speech"])


class StartQuizHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("StartQuiz")(handler_input)

    def handle(self, handler_input):
        session = _session(handler_input)
        if session.get("GAME_RUNNING") == 1:
            output = render_template("playing")
            session["last_speech"] = output
            return _speak(handler_input, output, reprompt=output)
        next_question = ask_question(handler_input)
        session["GAME_RUNNING"] = 1
        session["last_speech"] = next_question
        return _speak(handler_input, next_question, reprompt=next_question)


class AskQuestionHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("Ask_Q")(handler_input)

    def handle(self, handler_input):
        next_question = ask_question(handler_input)
        session = _session(handler_input)
        session["last_speech"] = next_question
        return _speak(handler_input, next_question, reprompt=next_question)


class AnswerQuestionHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("AnswerQuestion")(handler_input)

    def handle(self, handler_input):
        session = _session(handler_input)
        slots = handler_input.request_envelope.request.intent.slots or {}
        slot = slots.get("user_answer")
        raw = slot.value if slot else None
        try:
            user_answer = int(raw) - 1
        except (TypeError, ValueError):
            output = render_template("error")
            session["last_speech"] = output
            return _speak(handler_input, output, reprompt=output)
        if not 0 <= user_answer < session["ANSWER_COUNT"]:
            output = render_template("error")
            session["last_speech"] = output
            return _speak(handler_input, output, reprompt=output)
        current_q_index = session["CURRENT_Q_INDEX"]
        if current_q_index < 9:
            correct_answer_index = session["CORRECT_ANSWER_INDEX"]
            score = session["SCORE"]
            session["CURRENT_Q_INDEX"] += 1

            next_question = ask_question(handler_input)

            if user_answer == correct_answer_index:
                score += 1
                session["SCORE"] = score
                logger.debug("correct")
                session["last_speech"] = next_question
                return _speak(
                    handler_input, "Correct. next " + next_question, reprompt=next_question
                )
            logger.debug("wrong")
            session["last_speech"] = next_question
            return _speak(
                handler_input,
                "Sorry that's wrong. Let's try another " + next_question,
                reprompt=next_question,
            )
        score = session["SCORE"]
        output = render_template("score", score=score)
        return _speak(handler_input, output, end_session=True)


class FallbackHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("AMAZON.FallbackIntent")(handler_input)

    def handle(self, handler_input):
        session = _session(handler_input)
        output = render_template("error")
        session["last_speech"] = output
        return _speak(handler_input, output, reprompt=output)


class RepeatHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("AMAZON.RepeatIntent")(handler_input)

    def handle(self, handler_input):
        session = _session(handler_input)
        repeat_speech = session.get("last_speech", "")
        return _speak(handler_input, repeat_speech, reprompt=repeat_speech)


class HelpHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("AMAZON.HelpIntent")(handler_input)

    def handle(self, handler_input):
        session = _session(handler_input)
        output = render_template("help")
        session["last_speech"] = output
        return _speak(handler_input, output, reprompt=output)


class GoodbyeHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return (
            is_intent_name("AMAZON.CancelIntent")(handler_input)
            or is_intent_name("AMAZON.StopIntent")(handler_input)
            or is_intent_name("AMAZON.NoIntent")(handler_input)
        )

    def handle(self, handler_input):
        return _speak(handler_input, "Good bye", end_session=True)


class SessionEndedRequestHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_request_type("SessionEndedRequest")(handler_input)

    def handle(self, handler_input):
        # nothing to persist: the session died with the request
        return handler_input.response_builder.response


class CatchAllExceptionHandler(AbstractExceptionHandler):
    def can_handle(self, handler_input, exception):
        return True

    def handle(self, handler_input, exception):
        logger.exception("unhandled error in skill", exc_info=exception)
        output = render_template("error")
        return _speak(handler_input, output, reprompt=output)


sb = SkillBuilder()
sb.add_request_handler(LaunchRequestHandler())
sb.add_request_handler(StartQuizHandler())
sb.add_request_handler(AskQuestionHandler())
sb.add_request_handler(AnswerQuestionHandler())
sb.add_request_handler(FallbackHandler())
sb.add_request_handler(RepeatHandler())
sb.add_request_handler(HelpHandler())
sb.add_request_handler(GoodbyeHandler())
sb.add_request_handler(SessionEndedRequestHandler())
sb.add_exception_handler(CatchAllExceptionHandler())

skill = sb.create()
