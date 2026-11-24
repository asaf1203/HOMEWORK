# Personal Chatbot with Evaluator and Improvement Loop

This project implements the assignment as a direct Python Actor-Critic pipeline.
Daniel Shalev and all profile details are fictional sample data.

## Requirements

- Python 3.12
- Ollama running locally
- The `gpt-oss:latest` Ollama model (the recorded experiments use this model)

```bash
ollama pull gpt-oss:latest
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The default configuration connects to `http://localhost:11434/v1`, so it needs no
external API key. To use another OpenAI-compatible endpoint, copy `.env.example`
to `.env` and fill in the applicable values. Never put a real key in
`.env.example`.

## Run

Start Ollama in a separate terminal:

```bash
ollama serve
```

From this `HomeWork` directory:

```bash
python app.py
```

Open the local URL printed by Gradio. The interface is in Hebrew. It shows only
the user's messages and final delivered responses. Drafts and evaluator feedback
are not shown in the UI; each session is saved separately as
`results/conversations/<conversation-id>.json`.

Run the five assignment scenarios manually through the Gradio interface. Save
their conversation screenshots and copy the corresponding per-conversation JSON
logs from `results/conversations/` into your submission evidence.

## Models and settings

- Generator: `gpt-oss:latest` through Ollama, temperature `0.2`
- Evaluator: `gpt-oss:latest` through Ollama, temperature `0`
- OpenAI-compatible endpoint: `http://localhost:11434/v1`
- Maximum attempts per question: 3

Both roles use the same model but receive separate system prompts and separate
calls. The evaluator receives the sources, question, approved history, candidate,
and required JSON schema. Its output is validated as `Evaluation` with Pydantic.

## Files

- `app.py`: Gradio interface and session state
- `pipeline.py`: bounded generation/evaluation/revision loop
- `llm.py`: OpenAI-compatible Actor and Critic calls
- `models.py`: Pydantic evaluation and log models
- `prompts.py`: separate role instructions
- `config.py`: environment settings and source loading
- `Person/`: fictional professional and personal sources
- `results/conversations/`: runtime logs, one JSON file per conversation
- `architecture.md`: process diagram
- `report.md`: short report

## Failure behavior

An invalid or incomplete evaluator result is a technical error, not an approval.
A model-call failure also stops the current question. Three valid content
rejections produce the fixed attempts-exhausted message. The attempt counter
resets for each new question while approved conversation history is preserved.
