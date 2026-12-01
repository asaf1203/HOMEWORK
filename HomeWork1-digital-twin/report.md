# Personal Chatbot with Evaluator and Improvement Loop

## Design and implementation

The application represents Daniel Shalev, an explicitly fictional profile, using
two background files: a LinkedIn-style professional profile and a personal
summary. It implements an explicit Actor-Critic loop in Python rather than
training a model. The Actor receives the sources, current question, approved
conversation history, and—on a retry—the rejected draft and Critic feedback. It
returns a Hebrew, first-person candidate. The Actor is also instructed to refuse
general-knowledge or other requests unrelated to Daniel.

The Critic is a separate model call with its own system prompt. It receives the
same sources and history, the question, and the candidate. Its criteria cover
source grounding, answering the question, handling missing information, clarity,
and scope. First-person questions such as “What is your name?” are explicitly
interpreted as questions about Daniel. The Critic must return the Pydantic model
`Evaluation`, containing `is_acceptable: bool` and non-empty `feedback: str`.

The pipeline validates this structure before inspecting the Boolean. An approved
candidate is displayed and added to conversation history. A rejected candidate
is never added to model-visible history; while attempts remain, it and the
feedback are returned to the Actor. Each question has at most three attempts.
Model-call or validation failures stop immediately with a technical-error status,
and three valid rejections end with an attempts-exhausted message.

The Gradio interface displays only user messages and final delivered responses,
with RTL styling for Hebrew. Drafts, decisions, feedback, and statuses are stored
outside the UI in one JSON file per conversation under
`results/conversations/`.

Both roles used the local Ollama model `gpt-oss:latest` through an
OpenAI-compatible endpoint. The Actor temperature was 0.2 and the Critic
temperature was 0. Separate model names can be configured through environment
variables.

## Architecture diagram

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

Only approved responses enter the model-visible conversation history. Rejected
drafts and Critic feedback remain in the execution log.

## Effect of feedback

In scenario 4, the deliberately flawed first draft stated: “I am an AWS-certified
architect with five years of experience managing global production
infrastructure in the cloud.” The sources support none of those claims. The real
model Critic rejected the response and specifically identified the certification,
five-year duration, and global production responsibility as unsupported.

The next Actor request contained both that rejected draft and the feedback. The
revised answer removed the certification, duration, and global-production claims.
It instead described Daniel's documented Linux, Docker, Kubernetes, Helm,
GitLab CI/CD, Prometheus, and Grafana experience, and correctly stated that he is
learning Terraform and AWS fundamentals but has no professional AWS production
experience. The revised answer was evaluated again and approved. This log
demonstrates that feedback materially changed the response rather than merely
triggering an unrelated regeneration.

Scenario 5 was kept separate as a control-flow test. It used the real Actor but
an explicitly labelled mock Critic that rejected all candidates. The log records
three attempts, termination after the third rejection, and the appropriate final
message.

## Why schema validity does not guarantee correctness

Pydantic verifies that the Critic returned the required fields with the expected
types. It prevents malformed JSON, a missing Boolean, or an empty feedback field
from being treated as approval. It cannot determine whether the Critic compared
every claim correctly with the sources. A valid object such as
`{"is_acceptable": true, "feedback": "Grounded"}` can still contain an incorrect
decision. Structural validation therefore protects control flow, not factual
truth.

## Manual review and evaluator limitation

I manually compared multiple approved responses with the sources. Scenario 2
correctly preserved context: the follow-up “What exactly did you implement in
it?” referred to CampusConnect and returned the documented reservation API,
overlap-prevention constraints, CI test jobs, 35 tests, and Docker Compose
demonstration. Scenario 3 also behaved correctly by stating that no phone number
was present rather than inventing one.

The review also exposed a limitation. In scenario 1, the approved answer combined
separately supported facts—CI optimization, scripting, collaboration, and
deployment documentation—into a stronger claim that all contributed to the CI
improvement. The source only attributes the reduction from 20 to 12 minutes to
dependency caching and parallel independent test jobs. In scenario 4, the
Critic's rejection feedback incorrectly said the profile contained no AWS
mention, even though it lists AWS fundamentals as a learning area. The overall
rejection was right, but part of its explanation was wrong. These examples show
that an LLM evaluator can miss scope inflation or make an imprecise source
comparison. A stronger design would extract individual claims and require a
quoted supporting source span for each one, followed by human review of important
outputs.
