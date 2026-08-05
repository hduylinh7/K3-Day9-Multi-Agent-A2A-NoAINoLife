import os
import json
import time
from datetime import datetime
from src.config import Config
from src.data_loader import DataLoader
from src.agents.coordinator import CoordinatorAgent

def load_input_cases() -> list[dict]:
    cases = []
    for filename in sorted(os.listdir(Config.INPUT_DIR)):
        if filename.endswith(".json") and filename.startswith("EC_"):
            with open(os.path.join(Config.INPUT_DIR, filename), "r", encoding="utf-8") as f:
                cases.append(json.load(f))
    return cases

def run_pipeline():
    start_time = time.time()
    
    # Initialize data layer
    print("Initializing Data Layer...")
    DataLoader.get_instance(Config.DATA_DIR)
    
    # Initialize coordinator
    print("Initializing Coordinator Agent...")
    coordinator = CoordinatorAgent()
    
    cases = load_input_cases()
    print(f"Loaded {len(cases)} cases to process.")
    
    os.makedirs(Config.LOGGING_DIR, exist_ok=True)
    trace_file_path = os.path.join(Config.LOGGING_DIR, "trace.jsonl")
    
    # Process cases
    traces = []
    
    # Clear existing trace file
    with open(trace_file_path, "w", encoding="utf-8") as f:
        pass
        
    for idx, case in enumerate(cases, 1):
        case_id = case["case_id"]
        print(f"Processing case {idx}/{len(cases)}: {case_id}...")
        
        try:
            resolution, trace_entry = coordinator.process_case(case)
            
            trace_entry["timestamp"] = datetime.now().isoformat()
            trace_entry["model"] = Config.MODEL_NAME
            
            # Write trace line immediately
            with open(trace_file_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(trace_entry, ensure_ascii=False) + "\n")
                
            traces.append(trace_entry)
        except Exception as e:
            print(f"Error processing {case_id}: {e}")
            
    total_time = time.time() - start_time
    avg_time = total_time / len(cases) if cases else 0
    
    # Generate metadata.json
    metadata = {
        "model": Config.MODEL_NAME,
        "parameter_size": "8B",
        "framework": "Python + OpenAI SDK + Pydantic",
        "provider": Config.LLM_PROVIDER,
        "runtime": "Python 3",
        "total_cases_processed": len(traces),
        "total_duration_seconds": round(total_time, 2),
        "avg_duration_seconds_per_case": round(avg_time, 2),
        "timestamp": datetime.now().isoformat()
    }
    
    metadata_path = os.path.join(Config.LOGGING_DIR, "metadata.json")
    root_metadata_path = "metadata.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    with open(root_metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    # Also copy trace.jsonl to root
    root_trace_path = "trace.jsonl"
    import shutil
    shutil.copyfile(trace_file_path, root_trace_path)
        
    print(f"Completed processing {len(traces)} cases in {round(total_time, 2)}s.")
    print("Outputs saved to output/ directory.")
    print("Trace and metadata saved to logging/ and root directory.")

if __name__ == "__main__":
    run_pipeline()
