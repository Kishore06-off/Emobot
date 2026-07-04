# Emobot Autonomous Core V3: Emotion-Driven Agentic AI System

**An AI that doesn’t just respond — it develops emotional behavior over time.**

Unlike traditional chatbots that react statelessly, Emobot continuously processes internal emotional states, memory, and time-based decay to develop adaptive behavior, autonomous responses, and personality shifts. 

It represents a step toward emotionally intelligent and behaviorally evolving AI systems. Powered by **Groq / Llama-3**, Emobot generates semantic, context-aware responses driven by its current emotional state and memory.

## Why This Matters

Most AI systems today are reactive and emotionless. Emobot introduces a new paradigm: AI systems that can feel, adapt, and evolve over time. 

This has applications in:
- **Mental health support systems** that adapt to user emotional states
- **Emotion-aware assistants** that build long-term rapport
- **Human-like robotics** and companion AI
- **Adaptive learning environments**

## How It Differs From Traditional AI

- **Traditional AI:** Stateless, reactive, task-driven  
- **Emobot:** Stateful, adaptive, emotionally evolving  

- **Traditional AI:** Responds only when prompted  
- **Emobot:** Acts autonomously based on internal emotional state  

- **Traditional AI:** No long-term behavioral change  
- **Emobot:** Develops personality through conditioning over time  

## Agentic AI Capabilities

Emobot operates as an autonomous agent with:
- **Continuous internal state updates:** Emotions drift and interact in the background via event loops.
- **Independent decision-making:** Responses scale and change based on emotional thresholds.
- **Spontaneous action triggers:** Proactive communication (e.g., reaching out when "lonely" or "panicked") without waiting for a user prompt.
- **Memory-driven behavioral adaptation:** Past interactions condition future emotional baselines.

## Demo Experience

What does it feel like to interact with Emobot?
- **Insult Emobot** → Stress (`tensin`) increases, responses become defensive or erratic.
- **Apologize** → Emotional recovery begins, trust starts rebuilding.
- **Ignore Emobot** → Loneliness rises, causing it to spontaneously initiate conversation.
- **Consistent Interaction** → Personality gradually shifts over time as conditioning builds long-term affection or anxiety.

This demonstrates a continuous emotional loop:
*Experience → Emotion → Memory → Adaptation → Behavior*

## Features

- **Liquid Emotion Engine:** Simulates complex emotional states using continuous variables (e.g., `bondin`, `tensin`, `rushite`) that influence how the bot perceives and reacts to interactions.
- **Continuous Decay Mechanics:** Emotions naturally drift and fade over time in a background event loop, mimicking natural biological and psychological processes.
- **Autonomous Triggers:** The bot can actively speak up without a prompt if certain emotional thresholds are met (e.g., feeling panicked or lonely).
- **Memory Systems:** Emobot features short-term and long-term memory, as well as conditioning mechanics to remember past interactions.
- **LLM Integration:** Utilizes the Groq API (Llama 3) to generate dynamic, semantic responses rather than relying solely on static templates.

## Project Structure

- `emobot/main.py`: The primary asynchronous entry point running the background emotion loop and input listener.
- `emobot/core/`: Contains the logic for the Emotion System (`engine.py`, `liquids.py`, `decay.py`, `interactions.py`).
- `emobot/nlp/`: Processes incoming text to calculate emotional deltas.
- `emobot/response/`: Handles the LLM interaction (via Groq) to generate text based on the current liquid state and context.
- `emobot/memory/`: Subsystems for short-term and long-term information retention and conditioning.
- `emobot/config/`: Configuration settings and thresholds.
- `emotion_bot.py`: A standalone heuristic/demonstration version of the bot.

## Prerequisites

- Python 3.8+
- Active **Groq API Key** for LLM generation.

## Setup & Execution

1. **Install Dependencies** (Ensure your virtual environment is activated):
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: Ensure you have the `groq` python package and any other required packages installed)*

2. **Set the Groq API Key**:
   You must set the `GROQ_API_KEY` environment variable for the semantic brain to boot correctly.

   *Windows (PowerShell):*
   ```powershell
   $env:GROQ_API_KEY="your-api-key-here"
   ```
   
   *Windows (CMD):*
   ```cmd
   set GROQ_API_KEY=your-api-key-here
   ```

   *Linux/Mac:*
   ```bash
   export GROQ_API_KEY="your-api-key-here"
   ```

3. **Run the Autonomous Core**:
   Start the main engine:
   ```bash
   python emobot/main.py
   ```

## Usage

Once started, Emobot will run a continuous background heartbeat.
- Type in the console to talk to Emobot.
- Watch as your words influence its emotional state (printed to the console).
- If you ignore Emobot for too long, its state will decay naturally and it may speak spontaneously based on its internal emotional thresholds.
- Type `quit` or `exit` to shut down the core.

## Future Vision

Emobot aims to evolve into a foundational emotional intelligence layer for robotics and human-AI interaction systems.

Future enhancements include:
- Integration with physical robotic systems
- Advanced voice emotion detection
- Multi-agent emotional ecosystems
- Personalized long-term behavioral modeling

This moves toward AI systems that do not just process information — but develop experience.
