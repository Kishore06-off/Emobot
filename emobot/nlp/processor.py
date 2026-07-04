import json
import os
import string
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

class NLPProcessor:
    def __init__(self, dataset_path=None):
        if dataset_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            dataset_path = os.path.join(base_dir, "data", "dataset.json")
        try:
            with open(dataset_path, "r") as f:
                self.dataset = json.load(f)
        except Exception:
            self.dataset = {}
        self.negations = {"not", "dont", "cant", "never", "wont", "isnt"}
        
        # Initialize the VADER Sentiment Analyzer
        self.sentiment_analyzer = SentimentIntensityAnalyzer()

    async def process(self, raw_text):
        deltas = {"luminos": 0.0, "calmos": 0.0, "rushite": 0.0, "tensin": 0.0, "bondin": 0.0}
        
        # 1. Macro Analysis (Caps, Length, Engagement) = Non-verbal cues
        stripped_text = raw_text.strip()
        if len(stripped_text) > 0:
            caps_ratio = sum(1 for c in raw_text if c.isupper()) / len(stripped_text)
            if caps_ratio > 0.4:  # High caps ratio indicating shouting/stress
                deltas["rushite"] += 0.3
                deltas["tensin"] += 0.2
                deltas["calmos"] -= 0.3
                deltas["bondin"] -= 0.1

        words_raw = raw_text.split()
        if len(words_raw) > 0 and len(words_raw) <= 3:
            # Very short responses can be seen as dismissive, hurting bonding
            deltas["bondin"] -= 0.15
            deltas["tensin"] += 0.1
        elif len(words_raw) > 15:
            # Long responses indicate high engagement and effort (builds connection)
            deltas["bondin"] += 0.2
            deltas["calmos"] += 0.1

        # 2. Punctuation Nuances & Emojis
        if "!!!" in raw_text:
            deltas["rushite"] += 0.2
            deltas["tensin"] += 0.15
        elif "..." in raw_text:
            deltas["calmos"] += 0.1
            deltas["tensin"] += 0.05  # Hesitation can imply slight tension or thoughtfulness
        if "?" in raw_text:
            deltas["rushite"] += 0.05  # Questions increase processing energy slightly

        emoji_deltas = {
            "😊": {"luminos": 0.2, "bondin": 0.1},
            "😄": {"luminos": 0.3, "bondin": 0.15},
            "😢": {"luminos": -0.3, "tensin": 0.2, "bondin": -0.1},
            "😭": {"luminos": -0.5, "tensin": 0.4, "bondin": -0.2},
            "😡": {"tensin": 0.5, "rushite": 0.4, "bondin": -0.3},
            "🤬": {"tensin": 0.7, "rushite": 0.6, "bondin": -0.5, "calmos": -0.4},
            "❤️": {"bondin": 0.5, "luminos": 0.3},
            "💔": {"bondin": -0.5, "tensin": 0.4, "luminos": -0.4},
            "🤔": {"calmos": 0.1, "rushite": 0.05},
        }

        for emoji, emoji_delta in emoji_deltas.items():
            if emoji in raw_text:
                for em, val in emoji_delta.items():
                    if em in deltas:
                        deltas[em] += val

        # Conversational cues
        lower_text = raw_text.lower()
        if any(greet in lower_text for greet in ["hello", "hi", "hey ", "greetings", "good morning", "good evening"]):
            deltas["bondin"] += 0.15
            deltas["luminos"] += 0.1
        elif any(bye in lower_text for bye in ["bye", "goodbye", "see ya", "cya", "farewell"]):
            # Dropping connection a bit but nothing crazy
            deltas["bondin"] -= 0.05
            deltas["tensin"] += 0.05

        # 3. Sentiment Analysis via VADER model
        sentiment_scores = self.sentiment_analyzer.polarity_scores(raw_text)
        compound = sentiment_scores['compound']  # From -1.0 (highly negative) to 1.0 (highly positive)
        
        # Length Normalization: dampen the impact of very long inputs
        word_count = len(words_raw) if len(words_raw) > 0 else 1
        if word_count > 10:
            compound = compound * (10.0 / word_count) ** 0.5
        
        # Translate VADER compound into our physiological/emotional liquid deltas
        if compound >= 0.05:
            # Positive Sentiment (Joy/Excitement)
            deltas["luminos"] += (compound * 0.8)  # Joy increases significantly
            deltas["bondin"] += (compound * 0.5)   # Connection increases
            deltas["tensin"] -= (compound * 0.3)   # Stress decreases
            deltas["calmos"] += (compound * 0.2)   # Calmness increases slightly
        elif compound <= -0.05:
            # Negative Sentiment (Sadness/Anger)
            abs_compound = abs(compound)
            deltas["luminos"] -= (abs_compound * 0.8) # Joy drops significantly
            deltas["tensin"] += (abs_compound * 0.6)  # Stress/Tension rises
            deltas["rushite"] += (abs_compound * 0.4) # Adrenaline rises (fight or flight)
            deltas["calmos"] -= (abs_compound * 0.5)  # Calmness drops
            
            # If deeply negative, bonding takes a hit
            if compound <= -0.5:
                deltas["bondin"] -= 0.3

        # 4. Micro Analysis (Specific Keyword Multipliers based on dictionary)
        # Keeps legacy word matching as fine-tuned tweaks alongside the broader model
        text_lower = raw_text.lower()
        for p in string.punctuation:
            text_lower = text_lower.replace(p, "")
        
        words = text_lower.split()
        for i, word in enumerate(words):
            if word in self.dataset:
                multiplier = 1.0
                if i > 0 and words[i-1] in self.negations:
                    multiplier = -1.0 
                for em, val in self.dataset[word].items():
                    if em in deltas:
                        deltas[em] += (val * multiplier * 0.5) # Scale dictionary impact down to let sentiment lead
                        
        return deltas
