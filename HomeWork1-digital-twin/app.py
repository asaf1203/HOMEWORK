"""Gradio interface for the Hebrew personal chatbot."""

from uuid import uuid4

import gradio as gr

from config import load_background_sources, load_settings
from llm import OpenAICompatibleLLM
from log_store import JsonLogStore
from models import ChatMessage
from pipeline import process_question


SETTINGS = load_settings()
SOURCES = load_background_sources()
GATEWAY = OpenAICompatibleLLM(SETTINGS)
LIVE_LOG_DIR = SETTINGS.log_path.parent / "conversations"

HEBREW_CHAT_CSS = """
#hebrew-chatbot .message,
#hebrew-chatbot .message-content,
#hebrew-chatbot .prose,
#hebrew-chatbot p,
#hebrew-chatbot li {
    direction: rtl !important;
    text-align: right !important;
    unicode-bidi: plaintext;
}
"""


def respond(
    message: str,
    displayed_chat: list[dict] | None,
    approved_history_data: list[dict] | None,
    conversation_id: str,
) -> tuple[str, list[dict], list[dict], str]:
    displayed_chat = list(displayed_chat or [])
    approved_history_data = list(approved_history_data or [])
    conversation_id = conversation_id or uuid4().hex
    if not message.strip():
        return "", displayed_chat, approved_history_data, conversation_id

    approved_history = [
        ChatMessage.model_validate(item) for item in approved_history_data
    ]
    log_store = JsonLogStore(LIVE_LOG_DIR / f"{conversation_id}.json")
    question_number = len(log_store.read()) + 1
    result = process_question(
        scenario_id=f"{conversation_id}-q{question_number}",
        question=message.strip(),
        history=approved_history,
        sources=SOURCES,
        gateway=GATEWAY,
        log_store=log_store,
    )

    displayed_chat.extend(
        [
            {"role": "user", "content": message.strip()},
            {"role": "assistant", "content": result.displayed_response},
        ]
    )
    if result.status == "approved":
        approved_history_data.extend(
            [
                {"role": "user", "content": message.strip()},
                {"role": "assistant", "content": result.displayed_response},
            ]
        )
    return (
        "",
        displayed_chat,
        approved_history_data,
        conversation_id,
    )


def clear_conversation() -> tuple[str, list, list, str]:
    return "", [], [], ""


with gr.Blocks(title="הצ'אטבוט האישי של דניאל שלו") as demo:
    gr.Markdown(
        """
        # הצ'אטבוט האישי של דניאל שלו
        פרופיל בדיוני לצורך מטלה אקדמית. התשובות מבוססות רק על מקורות הרקע.
        """
    )
    approved_history_state = gr.State([])
    conversation_id_state = gr.State("")
    chatbot = gr.Chatbot(label="שיחה", height=430, elem_id="hebrew-chatbot")
    message_box = gr.Textbox(
        label="השאלה שלך",
        placeholder="לדוגמה: איך שיפרת את תהליך ה-CI?",
        rtl=True,
    )
    with gr.Row():
        send_button = gr.Button("שליחה", variant="primary")
        clear_button = gr.Button("ניקוי השיחה")

    submit_outputs = [
        message_box,
        chatbot,
        approved_history_state,
        conversation_id_state,
    ]
    message_box.submit(
        respond,
        inputs=[
            message_box,
            chatbot,
            approved_history_state,
            conversation_id_state,
        ],
        outputs=submit_outputs,
    )
    send_button.click(
        respond,
        inputs=[
            message_box,
            chatbot,
            approved_history_state,
            conversation_id_state,
        ],
        outputs=submit_outputs,
    )
    clear_button.click(
        clear_conversation,
        outputs=submit_outputs,
    )


if __name__ == "__main__":
    demo.launch(css=HEBREW_CHAT_CSS)
