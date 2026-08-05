from src.schemas.output_schema import OutputResolution
import json
import os

class VerifierAgent:
    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
    def validate_and_save(self, resolution_dict: dict) -> bool:
        try:
            # Validate using Pydantic model
            validated_output = OutputResolution(**resolution_dict)
            
            # Save to file
            file_path = os.path.join(self.output_dir, f"{validated_output.case_id}.json")
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(validated_output.model_dump(), f, indent=2, ensure_ascii=False)
            return True
            
        except Exception as e:
            print(f"Validation Error for {resolution_dict.get('case_id')}: {e}")
            return False
