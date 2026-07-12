"""
Comprehensive Core Functionality Test Script
Tests all critical fixes: state-aware NLP, memory isolation, trauma triggers, etc.
"""

import asyncio
import sys
import os
import time
from pathlib import Path

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from emobot.core.engine import EmotionEngine
from emobot.nlp.processor import NLPProcessor
from emobot.session_manager import SessionManager
from emobot.memory.long_term import LongTermMemory
from emobot.memory.episodic import EpisodicMemory

class TestResults:
    def __init__(self):
        self.passed = []
        self.failed = []
    
    def record(self, test_name, passed, message=""):
        if passed:
            self.passed.append((test_name, message))
            print(f"✅ PASS: {test_name} - {message}")
        else:
            self.failed.append((test_name, message))
            print(f"❌ FAIL: {test_name} - {message}")
    
    def summary(self):
        total = len(self.passed) + len(self.failed)
        print(f"\n{'='*60}")
        print(f"Test Results: {len(self.passed)}/{total} passed")
        if self.failed:
            print(f"\nFailed Tests:")
            for test, msg in self.failed:
                print(f"  - {test}: {msg}")
        print(f"{'='*60}")
        return len(self.failed) == 0

def test_scale_unification(results):
    """Test that internal scale is 0-1 and display is 0-100"""
    print("\n🧪 Testing Scale Unification...")
    
    engine = EmotionEngine(session_id="test_scale")
    initial_state = engine.state.to_dict()
    
    # Check initial values are 0.5 (neutral)
    for emotion, value in initial_state.items():
        if not (0.4 <= value <= 0.6):
            results.record("Scale Unification - Initial State", False, 
                          f"{emotion} = {value}, expected ~0.5")
            return
    
    results.record("Scale Unification - Initial State", True, 
                  f"All emotions at neutral (~0.5)")
    
    # Check display conversion
    from emobot.core.liquids import to_display_state
    display_state = to_display_state(initial_state)
    
    for emotion, value in display_state.items():
        if not (40 <= value <= 60):
            results.record("Scale Unification - Display Conversion", False,
                          f"{emotion} display = {value}, expected ~50")
            return
    
    results.record("Scale Unification - Display Conversion", True,
                  f"Display values correctly scaled to 0-100")

def test_emotion_movement(results):
    """Test that emotions actually move significantly with insults"""
    print("\n🧪 Testing Emotion Movement...")
    
    engine = EmotionEngine(session_id="test_movement")
    nlp = NLPProcessor()
    
    # Get initial state
    initial_tensin = engine.state.tensin
    
    # Send 3 insults in a row
    insults = ["You're stupid", "I hate you", "You're worthless"]
    for insult in insults:
        deltas = asyncio.run(nlp.process(insult))
        engine.process_deltas(deltas, insult, user_id="test_user")
    
    final_tensin = engine.state.tensin
    tensin_increase = final_tensin - initial_tensin
    
    # Should increase by at least 0.2 (20%)
    if tensin_increase < 0.2:
        results.record("Emotion Movement - Insult Amplification", False,
                      f"Tensin increased by {tensin_increase:.3f}, expected >0.2")
    else:
        results.record("Emotion Movement - Insult Amplification", True,
                      f"Tensin increased by {tensin_increase:.3f}")
    
    # Test apology recovery
    apology = "I'm sorry, I didn't mean to hurt you"
    deltas = asyncio.run(nlp.process(apology))
    before_apology = engine.state.tensin
    engine.process_deltas(deltas, apology, user_id="test_user")
    after_apology = engine.state.tensin
    
    tensin_decrease = before_apology - after_apology
    if tensin_decrease > 0:
        results.record("Emotion Movement - Apology Recovery", True,
                      f"Tensin decreased by {tensin_decrease:.3f}")
    else:
        results.record("Emotion Movement - Apology Recovery", False,
                      f"Tensin didn't decrease, went from {before_apology:.3f} to {after_apology:.3f}")

def test_state_aware_nlp(results):
    """Test that current emotional state affects NLP processing"""
    print("\n🧪 Testing State-Aware NLP...")
    
    nlp = NLPProcessor()
    
    # Test 1: Normal state
    normal_deltas = asyncio.run(nlp.process("You're stupid", current_state={"tensin": 0.5}))
    
    # Test 2: Stressed state (should amplify negative)
    stressed_deltas = asyncio.run(nlp.process("You're stupid", current_state={"tensin": 0.8}))
    
    if stressed_deltas["tensin"] > normal_deltas["tensin"]:
        results.record("State-Aware NLP - Stress Amplification", True,
                      f"Stressed: {stressed_deltas['tensin']:.3f} > Normal: {normal_deltas['tensin']:.3f}")
    else:
        results.record("State-Aware NLP - Stress Amplification", False,
                      f"Stressed: {stressed_deltas['tensin']:.3f} not > Normal: {normal_deltas['tensin']:.3f}")
    
    # Test 3: Low trust state (should reduce positive)
    normal_positive = asyncio.run(nlp.process("I love you", current_state={"bondin": 0.5}))
    low_trust_positive = asyncio.run(nlp.process("I love you", current_state={"bondin": 0.2}))
    
    if low_trust_positive["bondin"] < normal_positive["bondin"]:
        results.record("State-Aware NLP - Trust Skepticism", True,
                      f"Low trust: {low_trust_positive['bondin']:.3f} < Normal: {normal_positive['bondin']:.3f}")
    else:
        results.record("State-Aware NLP - Trust Skepticism", False,
                      f"Low trust: {low_trust_positive['bondin']:.3f} not < Normal: {normal_positive['bondin']:.3f}")

def test_memory_isolation(results):
    """Test that different sessions have isolated memory"""
    print("\n🧪 Testing Memory Isolation...")
    
    # Create two sessions with different IDs
    session_manager = SessionManager()
    session_a = session_manager.create_session(personality_seed="volatile")
    session_b = session_manager.create_session(personality_seed="stoic")
    
    # Check that they have different memory files
    ltm_a = session_a.engine.ltm
    ltm_b = session_b.engine.ltm
    
    if ltm_a.session_id != ltm_b.session_id:
        results.record("Memory Isolation - Session IDs", True,
                      f"Session A: {ltm_a.session_id}, Session B: {ltm_b.session_id}")
    else:
        results.record("Memory Isolation - Session IDs", False,
                      f"Both sessions have same ID: {ltm_a.session_id}")
    
    # Check memory files are different
    if ltm_a.memory_file != ltm_b.memory_file:
        results.record("Memory Isolation - Memory Files", True,
                      f"Session A: {ltm_a.memory_file}, Session B: {ltm_b.memory_file}")
    else:
        results.record("Memory Isolation - Memory Files", False,
                      f"Both sessions use same file: {ltm_a.memory_file}")
    
    # Check episodic memory isolation
    episodic_a = session_a.engine.episodic
    episodic_b = session_b.engine.episodic
    
    if episodic_a.storage_path != episodic_b.storage_path:
        results.record("Memory Isolation - Episodic Files", True,
                      f"Session A: {episodic_a.storage_path}, Session B: {episodic_b.storage_path}")
    else:
        results.record("Memory Isolation - Episodic Files", False,
                      f"Both sessions use same DB: {episodic_a.storage_path}")
    
    # Test that stress in session A doesn't affect session B
    nlp = NLPProcessor()
    deltas = asyncio.run(nlp.process("You're stupid"))
    session_a.engine.process_deltas(deltas, "You're stupid", user_id="user_a")
    
    tensin_a = session_a.engine.state.tensin
    tensin_b = session_b.engine.state.tensin
    
    if tensin_a > tensin_b:
        results.record("Memory Isolation - State Independence", True,
                      f"Session A tensin: {tensin_a:.3f} > Session B tensin: {tensin_b:.3f}")
    else:
        results.record("Memory Isolation - State Independence", False,
                      f"Session A tensin: {tensin_a:.3f} not > Session B tensin: {tensin_b:.3f}")

def test_trauma_triggers(results):
    """Test that trauma keywords get amplified"""
    print("\n🧪 Testing Trauma Trigger Amplification...")
    
    nlp = NLPProcessor()
    
    # Test trauma keyword
    trauma_deltas = asyncio.run(nlp.process("I hate you"))
    normal_deltas = asyncio.run(nlp.process("I'm sad"))
    
    # Trauma keywords should have higher tensin impact
    if trauma_deltas["tensin"] > normal_deltas["tensin"]:
        results.record("Trauma Triggers - Amplification", True,
                      f"Trauma 'hate': {trauma_deltas['tensin']:.3f} > Normal 'sad': {normal_deltas['tensin']:.3f}")
    else:
        results.record("Trauma Triggers - Amplification", False,
                      f"Trauma 'hate': {trauma_deltas['tensin']:.3f} not > Normal 'sad': {normal_deltas['tensin']:.3f}")
    
    # Test specific trauma keywords
    trauma_keywords = ["hate", "stupid", "worthless", "leave"]
    for keyword in trauma_keywords:
        deltas = asyncio.run(nlp.process(f"You're {keyword}"))
        if deltas["tensin"] > 0.3:  # Should have significant impact
            results.record(f"Trauma Triggers - '{keyword}'", True,
                          f"Tensin impact: {deltas['tensin']:.3f}")
        else:
            results.record(f"Trauma Triggers - '{keyword}'", False,
                          f"Tensin impact too low: {deltas['tensin']:.3f}")
    
    # Test multi-word trauma phrases
    trauma_phrases = ["go away", "shut up"]
    for phrase in trauma_phrases:
        deltas = asyncio.run(nlp.process(phrase))
        if deltas["tensin"] > 0.3:  # Should have significant impact
            results.record(f"Trauma Triggers - '{phrase}'", True,
                          f"Tensin impact: {deltas['tensin']:.3f}")
        else:
            results.record(f"Trauma Triggers - '{phrase}'", False,
                          f"Tensin impact too low: {deltas['tensin']:.3f}")

def test_personality_seed_wiring(results):
    """Test that personality seeds affect engine traits"""
    print("\n🧪 Testing Personality Seed Wiring...")
    
    volatile_engine = EmotionEngine(personality_seed="volatile", session_id="test_volatile")
    stoic_engine = EmotionEngine(personality_seed="stoic", session_id="test_stoic")
    
    # Check that traits are different
    if volatile_engine.traits["sensitivity"] != stoic_engine.traits["sensitivity"]:
        results.record("Personality Seeds - Trait Differences", True,
                      f"Volatile sensitivity: {volatile_engine.traits['sensitivity']:.2f}, Stoic: {stoic_engine.traits['sensitivity']:.2f}")
    else:
        results.record("Personality Seeds - Trait Differences", False,
                      f"Both have same sensitivity: {volatile_engine.traits['sensitivity']:.2f}")
    
    # Volatile should have higher sensitivity
    if volatile_engine.traits["sensitivity"] > stoic_engine.traits["sensitivity"]:
        results.record("Personality Seeds - Volatile More Sensitive", True,
                      f"Volatile: {volatile_engine.traits['sensitivity']:.2f} > Stoic: {stoic_engine.traits['sensitivity']:.2f}")
    else:
        results.record("Personality Seeds - Volatile More Sensitive", False,
                      f"Volatile: {volatile_engine.traits['sensitivity']:.2f} not > Stoic: {stoic_engine.traits['sensitivity']:.2f}")
    
    # Stoic should have higher resilience
    if stoic_engine.traits["resilience"] > volatile_engine.traits["resilience"]:
        results.record("Personality Seeds - Stoic More Resilient", True,
                      f"Stoic: {stoic_engine.traits['resilience']:.2f} > Volatile: {volatile_engine.traits['resilience']:.2f}")
    else:
        results.record("Personality Seeds - Stoic More Resilient", False,
                      f"Stoic: {stoic_engine.traits['resilience']:.2f} not > Volatile: {volatile_engine.traits['resilience']:.2f}")

def test_stm_momentum(results):
    """Test that STM momentum affects emotion processing"""
    print("\n🧪 Testing STM Momentum...")
    
    engine = EmotionEngine(session_id="test_momentum")
    nlp = NLPProcessor()
    
    # Send 3 hostile messages in a row
    hostile_messages = ["You're stupid", "I hate you", "You're worthless"]
    for msg in hostile_messages:
        deltas = asyncio.run(nlp.process(msg))
        engine.process_deltas(deltas, msg, user_id="test_user")
    
    # Check STM has history
    if len(engine.stm.history) > 0:
        results.record("STM Momentum - History Storage", True,
                      f"STM has {len(engine.stm.history)} interactions")
    else:
        results.record("STM Momentum - History Storage", False,
                      "STM has no history")
    
    # Check trend calculation
    trend = engine.stm.get_recent_trend("tensin")
    if trend != 0.0:
        results.record("STM Momentum - Trend Calculation", True,
                      f"Tensin trend: {trend:.3f}")
    else:
        results.record("STM Momentum - Trend Calculation", False,
                      f"Tensin trend is 0.0")

def test_developmental_bias(results):
    """Test that developmental learning uses bias not overwrite"""
    print("\n🧪 Testing Developmental Bias...")
    
    engine = EmotionEngine(session_id="test_developmental")
    nlp = NLPProcessor()
    
    # Get initial state
    initial_luminos = engine.state.luminos
    
    # Send a message
    deltas = asyncio.run(nlp.process("I love you"))
    engine.process_deltas(deltas, "I love you", user_id="test_user")
    
    final_luminos = engine.state.luminos
    
    # Should have changed but not completely overwritten
    change = abs(final_luminos - initial_luminos)
    if change > 0 and change < 0.5:
        results.record("Developmental Bias - Not Overwrite", True,
                      f"Luminos changed by {change:.3f} (not overwritten)")
    else:
        results.record("Developmental Bias - Not Overwrite", False,
                      f"Luminos change {change:.3f} suggests overwrite or no effect")

def test_sustained_coupling(results):
    """Test that sustained coupling affects emotions"""
    print("\n🧪 Testing Sustained Coupling...")
    
    engine = EmotionEngine(session_id="test_coupling")
    nlp = NLPProcessor()
    
    # Get initial calmos
    initial_calmos = engine.state.calmos
    
    # Create chronic high tensin
    engine.state.tensin = 0.8
    engine.state.clamp()
    
    # Apply interactions (should drain calmos due to chronic tensin)
    engine.interactions.apply_rules(engine.state)
    
    final_calmos = engine.state.calmos
    calmos_drop = initial_calmos - final_calmos
    
    if calmos_drop > 0:
        results.record("Sustained Coupling - Chronic Tensin Drains Calmos", True,
                      f"Calmos dropped by {calmos_drop:.3f}")
    else:
        results.record("Sustained Coupling - Chronic Tensin Drains Calmos", False,
                      f"Calmos didn't drop: {initial_calmos:.3f} -> {final_calmos:.3f}")

def test_idle_drift(results):
    """Test that idle time affects emotions"""
    print("\n🧪 Testing Idle Drift...")
    
    engine = EmotionEngine(session_id="test_idle")
    
    # Get initial bondin
    initial_bondin = engine.state.bondin
    
    # Simulate idle time by setting last_user_message_time to past
    engine.last_user_message_time = time.time() - 120  # 2 minutes ago
    
    # Process tick
    engine.process_deltas({}, "<tick>")
    
    final_bondin = engine.state.bondin
    bondin_drop = initial_bondin - final_bondin
    
    if bondin_drop > 0:
        results.record("Idle Drift - Loneliness Effect", True,
                      f"Bondin dropped by {bondin_drop:.3f} due to idle time")
    else:
        results.record("Idle Drift - Loneliness Effect", False,
                      f"Bondin didn't drop: {initial_bondin:.3f} -> {final_bondin:.3f}")

def main():
    print("="*60)
    print("Emobot Core Functionality Test Suite")
    print("="*60)
    
    results = TestResults()
    
    try:
        # Run all tests
        test_scale_unification(results)
        test_emotion_movement(results)
        test_state_aware_nlp(results)
        test_memory_isolation(results)
        test_trauma_triggers(results)
        test_personality_seed_wiring(results)
        test_stm_momentum(results)
        test_developmental_bias(results)
        test_sustained_coupling(results)
        test_idle_drift(results)
        
        # Print summary
        success = results.summary()
        
        if success:
            print("\n✅ All tests passed! Core functionality is working correctly.")
            return 0
        else:
            print(f"\n❌ {len(results.failed)} test(s) failed. Review and fix issues.")
            return 1
            
    except Exception as e:
        print(f"\n❌ Test suite crashed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())
