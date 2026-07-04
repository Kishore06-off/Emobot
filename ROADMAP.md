# Emobot Commercial Roadmap

This document outlines the lean-startup commercial strategy for the Emobot Cognitive Engine.

## Phase 1: Core Finalization & Companion App MVP (Current)
- **Goal:** Release a single, highly polished Companion App to the public to prove the technology and gain early adopters.
- **Milestones:**
  - [x] Abstract Emotion Engine from standard NLP/LLM layers.
  - [x] Implement the 500-message Personality Lock & Trauma processing.
  - [ ] Polish the React Frontend (Chat UI + Emotion Meters).
  - [ ] Deploy MVP to a scalable cloud host (AWS/GCP/Render) using the existing Docker Compose setup.

## Phase 2: The 'Predefined Characters' Platform (Monetization)
- **Goal:** Launch a commercial website where users can chat with various predefined personalities. This shifts the project from a tech-demo to a revenue-generating SaaS.
- **Technical Implementation:** 
  - Utilize the existing personality_seed argument in pi.py and SessionManager. 
  - Instead of starting every bot in 'Infancy', start premium bots in 'Adulthood' with pre-locked personality_traits (e.g., The Stoic Mentor, The Anxious Best Friend, The Chaotic Entertainer).
  - **Revenue Model:** Free users get basic fluid bots. Paid users get access to premium, highly-specialized locked personalities or the ability to 'save' and host their custom-raised companions permanently.

## Phase 3: Studio Expansion & Scaling
- **Goal:** Use revenue from Phase 2 to recruit a dedicated team (UI/UX designers, C++ Game Devs, Data Scientists).
- **Milestones:**
  - Build out the Middleware API with proper API key portals and Stripe billing for developers.
  - Create the Unity/Unreal Engine SDK plugins to sell to indie and AAA game studios.
  - Transition the SessionManager from local memory to a distributed Redis cluster to support millions of concurrent connections.