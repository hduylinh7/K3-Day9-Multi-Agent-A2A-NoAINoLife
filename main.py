import os
import glob
import json
import zipfile
from src.db import OlistDB
from src.agents import CoordinatorAgent, MODEL_NAME, MODEL_PARAM_SIZE

def main():
    print("==================================================")
    print("Multi-Agent E-commerce Dispute Resolution Engine")
    print("==================================================")

    # 1. Initialize SQLite Database
    print("\n[Step 1/5] Loading Olist CSV dataset into SQLite database...")
    db = OlistDB(db_path=":memory:", data_dir="data")

    # 2. Prepare output and logging directories
    output_dir = "output"
    logging_dir = "logging"
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(logging_dir, exist_ok=True)

    # Clean existing files in output/ except .gitkeep if present, or remove .gitkeep for clean zip
    for f in glob.glob(os.path.join(output_dir, "*")):
        if os.path.isfile(f):
            os.remove(f)

    # 3. Find input cases
    input_files = sorted(glob.glob("input/EC_*.json"))
    print(f"\n[Step 2/5] Found {len(input_files)} input cases in input/ directory.")

    coordinator = CoordinatorAgent(db)
    all_traces = []

    # 4. Process all 50 cases
    print("\n[Step 3/5] Processing cases with Multi-Agent Engine...")
    for idx, case_path in enumerate(input_files, 1):
        filename = os.path.basename(case_path)
        final_output, case_traces = coordinator.process_case(case_path)
        all_traces.extend(case_traces)

        # Write output file
        out_path = os.path.join(output_dir, filename)
        with open(out_path, "w", encoding="utf-8") as out_f:
            json.dump(final_output, out_f, indent=2, ensure_ascii=False)

        print(f"  [{idx:02d}/50] Processed {filename} -> Issue: {final_output['assessment']['primary_issue']} | Refund: {final_output['financial_resolution']['recommended_refund_brl']} BRL")

    # 5. Write logging/trace.jsonl
    print("\n[Step 4/5] Writing execution traces to logging/trace.jsonl...")
    trace_file = os.path.join(logging_dir, "trace.jsonl")
    with open(trace_file, "w", encoding="utf-8") as tr_f:
        for t in all_traces:
            tr_f.write(json.dumps(t, ensure_ascii=False) + "\n")

    # 6. Write logging/metadata.json
    metadata = {
        "model": MODEL_NAME,
        "parameter_size": MODEL_PARAM_SIZE,
        "framework": "Multi-Agent Architecture (Agent-to-Agent Handoff)",
        "runtime": "Python 3.10 / SQLite",
        "processed_cases": len(input_files)
    }
    meta_file = os.path.join(logging_dir, "metadata.json")
    with open(meta_file, "w", encoding="utf-8") as m_f:
        json.dump(metadata, m_f, indent=2, ensure_ascii=False)

    # 7. Create output.zip containing exactly 50 JSON files
    zip_filename = "output.zip"
    print(f"\n[Step 5/5] Packaging {output_dir}/ into {zip_filename}...")
    with zipfile.ZipFile(zip_filename, "w", zipfile.ZIP_DEFLATED) as zipf:
        output_jsons = sorted(glob.glob(os.path.join(output_dir, "EC_*.json")))
        for json_path in output_jsons:
            arcname = os.path.basename(json_path) # store EC_001.json directly at root of zip
            zipf.write(json_path, arcname=arcname)

    print("\n==================================================")
    print(f"SUCCESS: Completed 50 cases!")
    print(f"  - Output JSONs: {output_dir}/ ({len(output_jsons)} files)")
    print(f"  - Trace log: {trace_file}")
    print(f"  - Metadata: {meta_file}")
    print(f"  - Submission ZIP: {zip_filename}")
    print("==================================================")

    db.close()

if __name__ == "__main__":
    main()
