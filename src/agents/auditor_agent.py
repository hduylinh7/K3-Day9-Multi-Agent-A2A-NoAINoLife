from src.agents.base_agent import BaseAgent
import json

class AuditorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="AuditorAgent",
            system_prompt=(
                "You are the Auditor Agent. Your job is to review a draft resolution proposed by the Policy Engine "
                "against the raw data summaries provided by the data agents. "
                "If the draft looks perfectly correct based on the policies, output the exact draft JSON. "
                "If you spot a hallucination or an error, correct it in your output JSON. "
                "IMPORTANT: Output ONLY valid JSON, nothing else."
            )
        )
        
    def review(self, draft_resolution: dict, agent_reports: dict) -> dict:
        prompt = (
            f"Here are the facts from the data agents:\n{json.dumps(agent_reports, indent=2)}\n\n"
            f"Here is the draft resolution:\n{json.dumps(draft_resolution, indent=2)}\n\n"
            "Please audit this resolution. If it is correct, return the JSON exactly as is. "
            "Return ONLY the JSON."
        )
        response_text = self.run(prompt)
        try:
            # Clean up potential markdown formatting from LLM
            clean_text = response_text.strip()
            if clean_text.startswith("```json"):
                clean_text = clean_text[7:]
            if clean_text.endswith("```"):
                clean_text = clean_text[:-3]
                
            return json.loads(clean_text)
        except Exception as e:
            print(f"AuditorAgent parsing error: {e}. Falling back to draft resolution.")
            return draft_resolution
