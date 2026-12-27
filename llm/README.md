# AI381 Part 2 | Agent and tracing

The agent runs separately from the existing FastAPI service. Only Part 1 knows
the production model and class mapping. Reusing it preserves preprocessing,
probability semantics and model updates. The LLM ranks reference excerpts.
It cannot set the prediction, fill missing values or generate a diagnosis.

## Run from the repository root

Use Python 3.12 in a clean virtual environment. The scikit-learn pin matches
the saved Part 1 estimator. Use public de-identified examples only.

    python -m pip install -r llm/requirements.txt
    python -m unittest discover -s tests -p test_agent.py -v
    python -m uvicorn app.main:app --port 8000

In a second terminal with the same environment, run the API smoke test.

    python -m llm.demo --api-only

It retrieves an Arabic document and sends row 0 of the public scikit-learn
dataset through the typed tool. This mode skips tracing. Without an LLM it
uses the highest lexical match. No input row is written to disk.

## Full demo with Student 1

Run MLflow in a separate terminal outside the repository to keep its database
and artifacts out of Git.

    python -m mlflow server --host 127.0.0.1 --port 5000

In PowerShell, from the repository root, supply the actual reachable URL and
model ID. Use a port forward for a cluster-only service when running locally.

    $env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"
    $env:LLM_CHAT_URL = Read-Host "Full OpenAI-compatible /v1/chat/completions URL"
    $env:LLM_MODEL = Read-Host "Served model ID"
    python -m llm.demo

Show the Arabic result, then the classification JSON. In the MLflow UI open
AI381-Agent > Traces and select the printed classification trace ID. Expand
predict to show the same result. The demo fails on LLM fallback, missing
spans or mismatched tool output. Capture evidence only after verification.

## Interface for the team

- Student 1 supplies LLM_CHAT_URL and LLM_MODEL for non-streaming chat
  completions. Only reference text and the question reach the model. For
  classification the query is fixed and no feature values are sent to the LLM.
  API_BASE_URL defaults to http://127.0.0.1:8000. Inside the cluster use
  http://breast-cancer-api.default.svc.cluster.local:8000.
- Student 3 can call run(question, features, blocked=True) from llm.agent
  to refuse before any tool or LLM call. The built-in phrase check is limited.
  For a reference question omit features. For classification use "Classify"
  or "صنف" and pass the feature dictionary. The CLI takes a full Part 1
  JSON body via --payload. See llm/tools.py for all 30 names.
- Student 4 can group root agent spans by route and status_code. Status values
  are ok, refused, invalid_features, no_match and api_unavailable. Children
  are retrieve (document_ids), predict (outcome and verified output), and
  llm (model, llm_status and mlflow.chat.tokenUsage when available).
  Measure latency from span durations. input_tokens, output_tokens and
  total_tokens are copied only when supplied. Missing usage is unknown.
  llm_status is ok, unconfigured, invalid_selection or unavailable. A fallback
  returns a local excerpt and preserves any valid backend result.
- Reference-only requests omit predict. Invalid classification input stops
  before retrieval. An API failure returns no prediction. Do not log patient
  data or put sensitive details in questions. Only de-identified demos belong
  on this tracking server because tool output is visible.

## Independent checks

    python -m llm.agent "What does probability_malignant mean?" --no-trace
    python -m llm.agent "Classify" --no-trace

The second command must return invalid_features. Reference search uses a
small bilingual keyword list and may miss paraphrases. This educational
project does not provide medical advice.
