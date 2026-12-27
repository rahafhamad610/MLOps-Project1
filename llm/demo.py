"""Run the two demo cases, then confirm that MLflow persisted the prediction."""
import argparse
import json
import time

from sklearn.datasets import load_breast_cancer

from .agent import run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-only", action="store_true")
    args = parser.parse_args()
    features = load_breast_cancer(as_frame=True).data.iloc[0].to_dict()
    for question, values in [("ما هي المدخلات؟", None), ("Classify", features)]:
        result = run(question, values, tracing=not args.api_only)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result["status"] != "ok":
            raise SystemExit("Demo failed. Check the endpoint and payload.")
        if not args.api_only and result["llm_status"] != "ok":
            raise SystemExit("Live LLM selection required. Check LLM_CHAT_URL and LLM_MODEL.")
    if args.api_only:
        return
    import mlflow
    for _ in range(20):
        trace = mlflow.get_trace(result["trace_id"])
        if trace:
            break
        time.sleep(0.5)
    if not trace:
        raise SystemExit("Trace unavailable. Check the tracking URI.")
    spans = {span.name: span for span in trace.data.spans}
    if not {"agent", "retrieve", "predict", "llm"} <= spans.keys():
        raise SystemExit("Missing spans")
    if spans["predict"].outputs != result["prediction"]:
        raise SystemExit("Stored tool output differs from the API result")
    print("Verified trace", result["trace_id"], sorted(spans))
    print("Usage:", spans["llm"].attributes.get("mlflow.chat.tokenUsage", "not reported"))


if __name__ == "__main__":
    main()
