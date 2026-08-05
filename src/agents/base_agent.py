import os
import json
from openai import OpenAI
from typing import List, Dict, Any, Callable

from src.config import Config

class BaseAgent:
    def __init__(self, name: str, system_prompt: str, tools_funcs: List[Callable] = None):
        self.name = name
        self.system_prompt = system_prompt
        
        provider = os.getenv("LLM_PROVIDER", Config.LLM_PROVIDER).lower()
        self.model_name = os.getenv("MODEL_NAME", Config.MODEL_NAME)
        
        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY")
            base_url = "https://api.groq.com/openai/v1"
        else:
            api_key = os.getenv("OPENROUTER_API_KEY")
            base_url = "https://openrouter.ai/api/v1"
            
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        
        self.tools_funcs = {f.__name__: f for f in (tools_funcs or [])}
        self.tools_schema = self._generate_tools_schema(tools_funcs) if tools_funcs else None

    def _generate_tools_schema(self, funcs: List[Callable]) -> List[Dict]:
        schemas = []
        for f in funcs:
            schemas.append({
                "type": "function",
                "function": {
                    "name": f.__name__,
                    "description": f.__doc__ or f"Call {f.__name__}",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {
                                "type": "string",
                                "description": "The order ID to lookup"
                            }
                        },
                        "required": ["order_id"]
                    }
                }
            })
        return schemas

    def run(self, user_message: str) -> str:
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        kwargs = {
            "model": self.model_name,
            "messages": messages,
            "temperature": 0.0,
        }
        
        if self.tools_schema:
            kwargs["tools"] = self.tools_schema
            kwargs["tool_choice"] = "auto"
            
        import time
        max_retries = 5
        base_wait = 2
        
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(**kwargs)
                message = response.choices[0].message
                
                # Handle tool calls
                if message.tool_calls:
                    messages.append(message)
                    for tool_call in message.tool_calls:
                        func_name = tool_call.function.name
                        args = json.loads(tool_call.function.arguments)
                        if func_name in self.tools_funcs:
                            result = self.tools_funcs[func_name](**args)
                        else:
                            result = f"Error: Tool {func_name} not found."
                            
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "name": func_name,
                            "content": str(result)
                        })
                    
                    # Second turn
                    kwargs["messages"] = messages
                    kwargs.pop("tools", None)
                    kwargs.pop("tool_choice", None)
                    final_response = self.client.chat.completions.create(**kwargs)
                    return final_response.choices[0].message.content
                    
                return message.content
            except Exception as e:
                err_msg = str(e).lower()
                if "rate_limit" in err_msg or "too many requests" in err_msg or "429" in err_msg:
                    if attempt < max_retries - 1:
                        wait_time = base_wait * (2 ** attempt)
                        print(f"[{self.name}] Rate limited. Waiting {wait_time}s...")
                        time.sleep(wait_time)
                        continue
                return f"Agent {self.name} encountered an error: {str(e)}"
