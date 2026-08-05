from src.agents.base_agent import BaseAgent
import json

class AuditorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="AuditorAgent",
            system_prompt=(
                "You are the Auditor Agent. Your job is to review a draft resolution proposed by the Policy Engine "
                "against the verification flags. "
                "If the draft looks correct, output the exact draft JSON. "
                "If there is a flag indicating an error, correct the JSON. "
                "IMPORTANT: Output ONLY valid JSON, starting with { and ending with }."
            )
        )
        
    def review(self, draft_resolution: dict, agent_reports: dict) -> dict:
        # Reduce prompt payload: only send the deterministic verification_result, not the full LLM summaries
        verification_result = agent_reports.get("verification_result", {})
        
        prompt = (
            f"Here are the verification flags (if any):\n{json.dumps(verification_result.get('flags', []), indent=2)}\n\n"
            f"Here is the draft resolution:\n{json.dumps(draft_resolution, indent=2)}\n\n"
            "Please audit this resolution. If it is correct, return the JSON exactly as is. "
            "Return ONLY the valid JSON block."
        )
        response_text = self.run(prompt)
        try:
            # Clean up potential markdown formatting from LLM
            clean_text = response_text.strip()
            if clean_text.startswith("```json"):
                clean_text = clean_text[7:]
            elif clean_text.startswith("```"):
                clean_text = clean_text[3:]
            if clean_text.endswith("```"):
                clean_text = clean_text[:-3]
                
            return json.loads(clean_text.strip())
        except Exception as e:
            print(f"AuditorAgent parsing error: {e}. Falling back to draft resolution.")
            return draft_resolution
