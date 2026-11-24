# Architecture diagram

```mermaid
flowchart TD
    user[Hebrew chat user] --> ui[Gradio interface]
    ui --> history[Approved conversation history]
    professional[Professional profile source] --> generator[Actor generator]
    personal[Personal summary source] --> generator
    history --> generator
    ui --> generator
    generator --> candidate[Candidate response]
    professional --> evaluator[Critic evaluator]
    personal --> evaluator
    history --> evaluator
    ui --> evaluator
    candidate --> evaluator
    evaluator --> validation[Pydantic Evaluation validation]
    validation -->|Invalid output or model failure| errorExit[Technical-error exit]
    validation -->|is_acceptable true| approvalExit[Approved response exit]
    approvalExit --> history
    approvalExit --> ui
    validation -->|is_acceptable false and attempts remain| feedback[Specific feedback]
    feedback -->|Feedback and rejected draft| generator
    validation -->|Third rejection| exhaustedExit[Attempts-exhausted exit]
    errorExit --> log[JSON execution log]
    approvalExit --> log
    exhaustedExit --> log
    errorExit --> ui
    exhaustedExit --> ui
```

Only an approved candidate is added to the model-visible conversation history.
Rejected candidates and critic feedback remain in the separate execution log.
