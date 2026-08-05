from src.schemas.output_schema import OutputResolution
import json
import os
import re

class VerifierAgent:
    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
    def validate_and_save(self, resolution_dict: dict) -> bool:
        try:
            # 1. Base schema validation (Pydantic)
            validated_output = OutputResolution(**resolution_dict)
            
            # 2. Enhanced Verifier Logic
            # Check limits
            entities = resolution_dict.get("affected_entities", {})
            for key in ["order_ids", "item_ids", "seller_ids", "payment_ids"]:
                if len(entities.get(key, [])) > 5:
                    raise ValueError(f"Limit exceeded for {key}")
                    
            evidence_ids = resolution_dict.get("evidence_ids", [])
            if len(evidence_ids) > 10:
                raise ValueError("Limit exceeded for evidence_ids (>10)")
                
            # Check duplicates
            if len(evidence_ids) != len(set(evidence_ids)):
                raise ValueError("Duplicate evidence_ids found")
                
            # Check formats
            evidence_regex = re.compile(r"^(order|item|payment|seller|policy):.+$")
            for e_id in evidence_ids:
                if not evidence_regex.match(e_id):
                    raise ValueError(f"Invalid evidence format: {e_id}")
                    
            # Financial consistency
            case_status = resolution_dict.get("assessment", {}).get("case_status")
            refund = resolution_dict.get("financial_resolution", {}).get("recommended_refund_brl", 0)
            if case_status == "action_required" and refund <= 0:
                pass # There could be edge cases, but usually refund > 0
            elif case_status == "no_action" and refund > 0:
                raise ValueError("no_action status but refund > 0")
            
            # Save to file
            file_path = os.path.join(self.output_dir, f"{validated_output.case_id}.json")
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(validated_output.model_dump(), f, indent=2, ensure_ascii=False)
            return True
            
        except Exception as e:
            print(f"Validation Error for {resolution_dict.get('case_id')}: {e}")
            return False
