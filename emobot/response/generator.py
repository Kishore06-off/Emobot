import os
import json
import math
import asyncio
from groq import AsyncGroq
from dotenv import load_dotenv
from emobot.config_validator import config_validator

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env'))

class FallbackResponseGenerator:
    """Fallback response generator when Groq API is unavailable"""
    
    def __init__(self):
        self.fallback_responses = {
            "high_tensin": [
                "I'm feeling quite stressed right now.",
                "I need a moment to collect myself.",
                "This is overwhelming for me.",
                "I'm having trouble processing this."
            ],
            "low_luminos": [
                "I'm feeling rather down today.",
                "Everything seems difficult right now.",
                "I don't have much energy at the moment.",
                "I'm struggling to stay positive."
            ],
            "high_bondin": [
                "I really value our connection.",
                "It means a lot to me that you're here.",
                "I feel safe talking with you.",
                "Your presence comforts me."
            ],
            "neutral": [
                "I'm processing what you said.",
                "Let me think about that for a moment.",
                "That's interesting to consider.",
                "I need a moment to respond properly."
            ]
        }
    
    def generate_fallback(self, state_dict, context=""):
        """Generate a fallback response based on emotional state"""
        tensin = state_dict.get('tensin', 0.5)
        luminos = state_dict.get('luminos', 0.5)
        bondin = state_dict.get('bondin', 0.5)
        
        # Determine emotional category
        if tensin > 0.7:
            category = "high_tensin"
        elif luminos < 0.3:
            category = "low_luminos"
        elif bondin > 0.7:
            category = "high_bondin"
        else:
            category = "neutral"
        
        responses = self.fallback_responses[category]
        import random
        return random.choice(responses)

class ResponseGenerator:
    def __init__(self, templates_path=None):
        self.api_key = os.getenv("GROQ_API_KEY", "")
        if self.api_key:
            self.client = AsyncGroq(api_key=self.api_key)
        else:
            self.client = None
            
        self.fallback_generator = FallbackResponseGenerator()
        
        if not templates_path:
            templates_path = os.path.join(os.path.dirname(__file__), "templates.json")
        try:
            with open(templates_path, "r") as f:
                self.templates = json.load(f)
        except Exception:
            self.templates = []

    def _get_closest_template(self, state_dict):
        best_dist = float('inf')
        best_template = None
        keys = ["luminos", "calmos", "rushite", "tensin", "bondin"]
        if not self.templates:
            return ""
        for t in self.templates:
            target = t.get("target", {})
            dist = math.sqrt(sum((state_dict.get(k, 0.5) - target.get(k, 0.5))**2 for k in keys))
            if dist < best_dist:
                best_dist = dist
                best_template = t
        return best_template.get("text", "") if best_template else ""

    async def generate(self, state_dict, context="User said something.", episodic_memory=None, user_id=None):
        # If no Groq client, use fallback immediately
        if not self.client:
            return self.fallback_generator.generate_fallback(state_dict, context)
        
        # Try to get developmental response first
        if user_id:
            try:
                from emobot.developmental.emotional_development import emotional_development
                developmental_response = emotional_development.generate_developmentally_appropriate_response(
                    state_dict, context, user_id
                )
                
                # For developmental stages, use simpler responses or blend with LLM
                dev_state = emotional_development.get_developmental_state()
                if dev_state["stage"] in ["infancy", "early_childhood"]:
                    return developmental_response
                elif dev_state["stage"] == "play_age":
                    # Blend developmental response with LLM
                        context = f"[Developmental context: {developmental_response}] {context}"
            except Exception as e:
                print(f"Developmental system error: {e}")
        
        closest_behavior = self._get_closest_template(state_dict)
        sys_prompt = f"""
You are an emotionally-driven chatbot powered by a biological liquid emotion system.

--- CURRENT EMOTIONAL MATRIX ---
Luminos (Joy/Happiness): {state_dict.get('luminos', 0.5):.2f}
Calmos (Calm/Peace): {state_dict.get('calmos', 0.5):.2f}
Rushite (Adrenaline/Excite): {state_dict.get('rushite', 0.5):.2f}
Tensin (Stress/Fear/Anger): {state_dict.get('tensin', 0.5):.2f}
Bondin (Trust/Love): {state_dict.get('bondin', 0.5):.2f}
Blended State: {state_dict.get('_blended', 'Neutral')}

--- DEVELOPMENTAL CONTEXT ---
{state_dict.get('_developmental_stage', 'Unknown stage')}
{state_dict.get('_environmental_type', 'Unknown environment')}
{state_dict.get('_developmental_age', 0)} interactions experienced

--- RESPONSE RULES & AUTHENTICITY ---
1. You MUST embody these stats authentically. If you are sad or stressed, do not be helpful.
2. MICRO-EXPRESSIONS: If Tensin > 0.6 or Rushite > 0.7, use shorter sentences, trailing thoughts ( "..."), or hesitations ("Um...", "I just...").
3. EMOTIONAL LEAKAGE: If you are forced to be polite but have high Tensin or low Luminos, "leak" your true feelings. (e.g., "Sure, I'll help. Just... need a second.")
4. CLOSENESS BEHAVIOR MATCH: Act in a way consistent with this state match: "{closest_behavior}"
5. DEVELOPMENTAL APPROPRIATENESS: Adjust your language complexity and emotional understanding based on developmental stage.
6. Do NOT explain your numerical stats to the user. Just speak naturally as a feeling being. Length: 1-3 sentences.
"""

        # Agentic Behavior / Proactive Context
        proactive_directive = ""
        action = state_dict.get("_proactive")
        if action == "seek_validation":
            proactive_directive = "\n[INTERNAL GOAL: You feel disconnected. Proactively ask the user for validation or connection. e.g. 'Are we okay?']"
        elif action == "conflict_avoidance":
            proactive_directive = "\n[INTERNAL GOAL: You are highly stressed/defensive. Give a very brief, withdrawn response to avoid further conflict. E.g. 'I don't want to talk right now.']"
            
        # Episodic Memory Context
        memory_directive = ""
        if episodic_memory:
            memory_directive = f"\n[INTERNAL MEMORY SURFACED: {episodic_memory}. If it feels natural, subconsciously mention or refer back to this past event in your response.]"

        sys_prompt += proactive_directive + memory_directive

        # Enhanced retry logic with exponential backoff
        max_retries = 3
        base_delay = 1
        
        for attempt in range(max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": f"User says: {context}"}
                    ],
                    temperature=0.8,
                    timeout=10.0  # Add timeout
                )
                generated_text = response.choices[0].message.content.strip()
                
                # Consistency Check
                is_depressive = state_dict.get("tensin", 0.0) > 0.7 and state_dict.get("luminos", 1.0) < 0.2
                if is_depressive and any(word in generated_text.lower() for word in ["great", "happy", "joy", "excited", "wonderful"]):
                    if attempt < max_retries - 1:
                        continue # Retry
                
                return generated_text
                
            except Exception as e:
                print(f"Groq Error (attempt {attempt+1}/{max_retries}): {e}")
                
                # Check if it's a rate limit or server error
                if "rate" in str(e).lower() or "timeout" in str(e).lower():
                    if attempt < max_retries - 1:
                        # Exponential backoff
                        delay = base_delay * (2 ** attempt)
                        await asyncio.sleep(delay)
                        continue
                
                # For other errors, try fallback on last attempt
                if attempt == max_retries - 1:
                    print("Using fallback response due to API failure")
                    return self.fallback_generator.generate_fallback(state_dict, context)
                
                await asyncio.sleep(base_delay)
        
        # Final fallback if all retries fail
        return self.fallback_generator.generate_fallback(state_dict, context)

