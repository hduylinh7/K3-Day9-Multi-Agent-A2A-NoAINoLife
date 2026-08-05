import os
import json
import glob
import zipfile
from src.data_loader import DataLoader
from src.agents import CoordinatorAgent, AgentTraceLogger

def main():
    input_dir = 'input'
    output_dir = 'output'
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs('logging', exist_ok=True)

    data_loader = DataLoader(data_dir='data')
    logger = AgentTraceLogger()
    coordinator = CoordinatorAgent(data_loader, logger)

    input_files = sorted(glob.glob(os.path.join(input_dir, 'EC_*.json')))
    print(f"Found {len(input_files)} cases in {input_dir}/")

    success_count = 0
    for file_path in input_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            case_input = json.load(f)

        case_id = case_input['case_id']
        output_data = coordinator.process_case(case_input)

        out_path = os.path.join(output_dir, f"{case_id}.json")
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        success_count += 1

    print(f"Successfully processed {success_count}/{len(input_files)} cases.")

    # Create output.zip with output/EC_xxx.json paths inside
    zip_path = 'output.zip'
    output_files = sorted(glob.glob(os.path.join(output_dir, 'EC_*.json')))
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in output_files:
            # Maintain relative path output/EC_xxx.json inside zip
            arcname = os.path.normpath(f).replace('\\', '/')
            zf.write(f, arcname)
    print(f"Created {zip_path} containing {len(output_files)} files with '{output_dir}/' prefix.")

    # Write trace.jsonl
    trace_file_root = 'trace.jsonl'
    trace_file_logging = os.path.join('logging', 'trace.jsonl')

    for tf in [trace_file_root, trace_file_logging]:
        with open(tf, 'w', encoding='utf-8') as f:
            for event in logger.traces:
                f.write(json.dumps(event, ensure_ascii=False) + '\n')
    print(f"Trace logs written to {trace_file_root} and {trace_file_logging} ({len(logger.traces)} events).")

    # Write metadata.json
    metadata = {
        "model": "qwen2.5-7b-instruct",
        "parameter_size": "7B",
        "framework": "custom-multiagent-framework-python",
        "runtime": "Python 3.12"
    }

    for mf in ['metadata.json', os.path.join('logging', 'metadata.json')]:
        with open(mf, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
    print("Metadata written to metadata.json.")

if __name__ == '__main__':
    main()
