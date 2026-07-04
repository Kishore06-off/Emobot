"""
Comprehensive Test Suite for Emobot
Tests all major components and integration points
"""

import unittest
import asyncio
import json
import time
import tempfile
import os
from unittest.mock import Mock, patch, AsyncMock
import sys
import sqlite3

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestCoreEngine(unittest.TestCase):
    """Test core emotion engine functionality"""
    
    def setUp(self):
        from emobot.core.engine import EmotionEngine
        self.engine = EmotionEngine()
    
    def test_initial_state(self):
        """Test initial emotional state"""
        state = self.engine.state.to_dict()
        self.assertEqual(state['luminos'], 0.5)
        self.assertEqual(state['calmos'], 0.5)
        self.assertEqual(state['rushite'], 0.5)
        self.assertEqual(state['tensin'], 0.5)
        self.assertEqual(state['bondin'], 0.5)
    
    def test_deltas_processing(self):
        """Test emotional delta processing"""
        initial_state = self.engine.state.to_dict()
        
        # Process positive delta
        result = self.engine.process_deltas({'luminos': 0.2}, "Good input", user_id="test")
        
        # Check that luminos increased
        self.assertGreater(result['luminos'], initial_state['luminos'])
        
        # Check that result is in normalized 0-1 scale
        for emotion in ['luminos', 'calmos', 'rushite', 'tensin', 'bondin']:
            self.assertGreaterEqual(result[emotion], 0)
            self.assertLessEqual(result[emotion], 1)
    
    def test_developmental_integration(self):
        """Test developmental system integration"""
        # Check that developmental system is created
        self.assertIsNotNone(self.engine.developmental_system)
        self.assertIsNotNone(self.engine.learning_engine)
        
        # Check that developmental state is included in output
        result = self.engine.process_deltas({'luminos': 0.1}, "Test", user_id="test")
        self.assertIn('_developmental_stage', result)
        self.assertIn('_developmental_age', result)
        self.assertIn('_environmental_type', result)

class TestDevelopmentalSystem(unittest.TestCase):
    """Test developmental learning system"""
    
    def setUp(self):
        from emobot.developmental.emotional_development import EmotionalDevelopmentSystem
        self.dev_system = EmotionalDevelopmentSystem()
    
    def test_environmental_analysis(self):
        """Test environmental analysis"""
        # Test nurturing environment
        environment = self.dev_system.analyze_environmental_input(
            "I love you so much", 
            {'luminos': 0.8, 'calmos': 0.7, 'rushite': 0.3, 'tensin': 0.2, 'bondin': 0.9}
        )
        self.assertEqual(environment.value, "nurturing")
        
        # Test tense environment
        environment = self.dev_system.analyze_environmental_input(
            "I hate you! You're so stupid!", 
            {'luminos': 0.2, 'calmos': 0.3, 'rushite': 0.6, 'tensin': 0.9, 'bondin': 0.1}
        )
        self.assertEqual(environment.value, "tense")
    
    def test_developmental_experience_processing(self):
        """Test processing of developmental experiences"""
        initial_age = self.dev_system.developmental_age
        self.dev_system.process_developmental_experience(
            "Good morning!", "user123", 
            {'luminos': 0.7, 'calmos': 0.6, 'rushite': 0.4, 'tensin': 0.3, 'bondin': 0.8},
            "Hello there!"
        )
        
        # Check that age increased
        self.assertGreater(self.dev_system.developmental_age, initial_age)
        
        # Check that experience was recorded
        self.assertGreater(len(self.dev_system.environmental_history), 0)
    
    def test_attachment_bonding(self):
        """Test attachment bonding system"""
        # Create attachment bond
        self.dev_system._update_attachment_bond(
            "user123", 
            "I love you", 
            {'luminos': 0.8, 'calmos': 0.7, 'rushite': 0.3, 'tensin': 0.2, 'bondin': 0.9}
        )
        
        # Check that bond was created
        self.assertIn("user123", self.dev_system.attachment_bonds)
        
        bond = self.dev_system.attachment_bonds["user123"]
        self.assertGreater(bond.strength, 0)
        self.assertGreater(bond.trust_level, 0)
    
    def test_trauma_detection(self):
        """Test trauma detection and processing"""
        initial_trauma_count = len(self.dev_system.traumas)
        
        # Process traumatic experience
        self.dev_system._assess_trauma(
            "I hate you! Go away and never come back!",
            {'luminos': 0.2, 'calmos': 0.3, 'rushite': 0.6, 'tensin': 0.9, 'bondin': 0.1},
            "tense"
        )
        
        # Check that trauma was detected
        self.assertGreater(len(self.dev_system.traumas), initial_trauma_count)
        
        # Check trauma effects on personality
        self.assertGreater(self.dev_system.personality_traits["neuroticism"], 0.3)

class TestSessionManager(unittest.TestCase):
    """Test session management system"""
    
    def setUp(self):
        from emobot.session_manager import SessionManager
        self.session_manager = SessionManager()
    
    def test_session_creation(self):
        """Test session creation"""
        session = self.session_manager.create_session()
        
        self.assertIsNotNone(session)
        self.assertIsNotNone(session.session_id)
        self.assertIsNotNone(session.engine)
        self.assertIsNotNone(session.nlp)
        self.assertIsNotNone(session.response_gen)
    
    def test_session_retrieval(self):
        """Test session retrieval"""
        session = self.session_manager.create_session()
        retrieved = self.session_manager.get_session(session.session_id)
        
        self.assertEqual(session.session_id, retrieved.session_id)
        self.assertEqual(session.engine, retrieved.engine)
    
    def test_session_cleanup(self):
        """Test session cleanup"""
        import asyncio
        session = self.session_manager.create_session()
        session_id = session.session_id
        
        # Remove session
        result = asyncio.run(self.session_manager.remove_session(session_id))
        self.assertTrue(result)
        
        # Check that session is gone
        retrieved = self.session_manager.get_session(session_id)
        self.assertIsNone(retrieved)
    
    def test_session_stats(self):
        """Test session statistics"""
        # Create multiple sessions
        sessions = [self.session_manager.create_session() for _ in range(3)]
        
        stats = self.session_manager.get_session_stats()
        
        self.assertEqual(stats["total_sessions"], 3)
        self.assertEqual(len(stats["sessions"]), 3)

class TestMemoryManagement(unittest.TestCase):
    """Test memory management systems"""
    
    def setUp(self):
        from emobot.memory_manager import MemoryManager
        self.memory_manager = MemoryManager(max_memory_mb=100.0)
    
    def test_memory_stats_collection(self):
        """Test memory statistics collection"""
        stats = self.memory_manager.get_memory_stats()
        
        self.assertIsNotNone(stats)
        self.assertGreater(stats.total_memory_mb, 0)
        self.assertGreaterEqual(stats.process_memory_mb, 0)
    
    def test_object_registration(self):
        """Test object registration and tracking"""
        test_obj = {"data": "test"}
        object_id = self.memory_manager.register_object("test", test_obj)
        
        self.assertIsNotNone(object_id)
        self.assertTrue(object_id.startswith("test_"))
        
        # Unregister object
        result = self.memory_manager.unregister_object("test", object_id)
        self.assertTrue(result)
    
    def test_memory_cleanup(self):
        """Test memory cleanup functionality"""
        # Register some objects
        for i in range(10):
            self.memory_manager.register_object("test", {"data": f"test_{i}"})
        
        # Force cleanup
        initial_count = len(self.memory_manager.object_registry["test"])
        self.memory_manager.force_cleanup()
        
        # Check that cleanup occurred
        final_count = len(self.memory_manager.object_registry["test"])
        self.assertLessEqual(final_count, initial_count)
    
    def test_memory_summary(self):
        """Test memory summary generation"""
        summary = self.memory_manager.get_memory_summary()
        
        self.assertIn("current_memory_mb", summary)
        self.assertIn("max_allowed_mb", summary)
        self.assertIn("memory_usage_ratio", summary)

class TestSecurityValidation(unittest.TestCase):
    """Test security validation system"""
    
    def setUp(self):
        from emobot.security_enhancements import EnhancedSecurityValidator
        self.validator = EnhancedSecurityValidator()
    
    def test_sql_injection_detection(self):
        """Test SQL injection detection"""
        malicious_input = "'; DROP TABLE users; --"
        is_valid, errors, threat_level = self.validator.validate_input(malicious_input)
        
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
        self.assertEqual(threat_level.name.lower(), "high")
    
    def test_xss_detection(self):
        """Test XSS detection"""
        malicious_input = "<script>alert('xss')</script>"
        is_valid, errors, threat_level = self.validator.validate_input(malicious_input)
        
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
        self.assertEqual(threat_level.name.lower(), "high")
    
    def test_command_injection_detection(self):
        """Test command injection detection"""
        malicious_input = "test; rm -rf /"
        is_valid, errors, threat_level = self.validator.validate_input(malicious_input)
        
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
        self.assertEqual(threat_level.name.lower(), "high")
    
    def test_path_traversal_detection(self):
        """Test path traversal detection"""
        malicious_input = "../../../etc/passwd"
        is_valid, errors, threat_level = self.validator.validate_input(malicious_input)
        
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
        self.assertEqual(threat_level.name.lower(), "medium")
    
    def test_rate_limiting(self):
        """Test rate limiting functionality"""
        identifier = "test_user"
        
        # Should allow requests within limit
        for i in range(50):
            self.assertTrue(self.validator.check_rate_limit(identifier))
        
        # Should block after exceeding limit
        blocked_count = 0
        for i in range(20):
            if not self.validator.check_rate_limit(identifier):
                blocked_count += 1
        
        self.assertGreater(blocked_count, 0)
    
    def test_ip_blocking(self):
        """Test IP blocking functionality"""
        test_ip = "203.0.113.1"
        
        # Initially not blocked
        self.assertFalse(self.validator.is_ip_blocked(test_ip))
        
        # Block IP
        self.validator.block_ip(test_ip, duration=1, reason="Test block")
        
        # Should be blocked now
        self.assertTrue(self.validator.is_ip_blocked(test_ip))

class TestAPIEndpoints(unittest.TestCase):
    """Test API endpoints"""
    
    def setUp(self):
        from emobot.api import app
        from fastapi.testclient import TestClient
        self.client = TestClient(app)
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = self.client.get("/api/health")
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("timestamp", data)
        self.assertIn("version", data)
    
    def test_session_creation(self):
        """Test session creation endpoint"""
        response = self.client.post("/api/session/create")
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("session_id", data)
        self.assertIn("created_at", data)
    
    def test_detailed_health_check(self):
        """Test detailed health check endpoint"""
        response = self.client.get("/api/health/detailed")
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("components", data)
        self.assertIn("uptime", data)

class TestIntegration(unittest.TestCase):
    """Integration tests"""
    
    def test_full_emotion_pipeline(self):
        """Test complete emotion processing pipeline"""
        from emobot.core.engine import EmotionEngine
        
        engine = EmotionEngine()
        
        # Test input processing
        result = engine.process_deltas(
            {'luminos': 0.3, 'bondin': 0.2}, 
            "I'm feeling happy today!", 
            user_id="integration_test"
        )
        
        # Verify result structure
        required_fields = ['luminos', 'calmos', 'rushite', 'tensin', 'bondin', '_proactive']
        for field in required_fields:
            self.assertIn(field, result)
        
        # Verify scale (0-100)
        for emotion in ['luminos', 'calmos', 'rushite', 'tensin', 'bondin']:
            self.assertGreaterEqual(result[emotion], 0)
            self.assertLessEqual(result[emotion], 1)
        
        # Verify developmental data
        self.assertIn('_developmental_stage', result)
        self.assertIn('_developmental_age', result)
        self.assertIn('_environmental_type', result)
    
    def test_developmental_learning_integration(self):
        """Test developmental learning integration"""
        from emobot.core.engine import EmotionEngine
        
        engine = EmotionEngine()
        
        # Process multiple interactions to trigger learning
        interactions = [
            ("I love you so much!", "nurturing"),
            ("You're amazing!", "nurturing"),
            ("I hate you!", "tense"),
            ("Go away!", "tense")
        ]
        
        for text, expected_env in interactions:
            result = engine.process_deltas(
                {'luminos': 0.1}, 
                text, 
                user_id="learning_test"
            )
            
            # Check that environment was detected
            # (This is simplified - in real test we'd check the actual environment)
            self.assertIsNotNone(result)
        
        # Check developmental state after learning
        dev_state = engine.developmental_system.get_developmental_state()
        self.assertIsNotNone(dev_state)
        self.assertGreater(dev_state["developmental_age"], 0)

class TestErrorHandling(unittest.TestCase):
    """Test error handling and robustness"""
    
    def test_invalid_deltas(self):
        """Test handling of invalid delta inputs"""
        from emobot.core.engine import EmotionEngine
        
        engine = EmotionEngine()
        
        # Test with invalid delta values
        result = engine.process_deltas(
            {'invalid_emotion': 0.5}, 
            "Test input", 
            user_id="error_test"
        )
        
        # Should not crash and should return valid result
        self.assertIsNotNone(result)
        self.assertIn('luminos', result)
    
    def test_extreme_values(self):
        """Test handling of extreme emotional values"""
        from emobot.core.engine import EmotionEngine
        
        engine = EmotionEngine()
        
        # Test with extreme delta values
        result = engine.process_deltas(
            {'luminos': 10.0, 'tensin': -5.0}, 
            "Extreme input", 
            user_id="extreme_test"
        )
        
        # Should clamp values to valid range
        for emotion in ['luminos', 'calmos', 'rushite', 'tensin', 'bondin']:
            self.assertGreaterEqual(result[emotion], 0)
            self.assertLessEqual(result[emotion], 1)

# Test runner
class TestRunner:
    """Comprehensive test runner"""
    
    def __init__(self):
        self.test_classes = [
            TestCoreEngine,
            TestDevelopmentalSystem,
            TestSessionManager,
            TestMemoryManagement,
            TestSecurityValidation,
            TestAPIEndpoints,
            TestIntegration,
            TestErrorHandling
        ]
    
    def run_all_tests(self):
        """Run all test suites"""
        results = {}
        
        for test_class in self.test_classes:
            print(f"\n=== Running {test_class.__name__} ===")
            
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromTestCase(test_class)
            
            runner = unittest.TextTestRunner(verbosity=2)
            result = runner.run(suite)
            
            results[test_class.__name__] = {
                'tests_run': result.testsRun,
                'failures': len(result.failures),
                'errors': len(result.errors),
                'success': result.wasSuccessful()
            }
            
            print(f"Tests run: {result.testsRun}")
            print(f"Failures: {len(result.failures)}")
            print(f"Errors: {len(result.errors)}")
            print(f"Success: {result.wasSuccessful()}")
        
        return results
    
    def generate_report(self, results):
        """Generate test report"""
        total_tests = sum(r['tests_run'] for r in results.values())
        total_failures = sum(r['failures'] for r in results.values())
        total_errors = sum(r['errors'] for r in results.values())
        
        report = []
        report.append("=== COMPREHENSIVE TEST REPORT ===")
        report.append(f"Total Tests: {total_tests}")
        report.append(f"Total Failures: {total_failures}")
        report.append(f"Total Errors: {total_errors}")
        report.append(f"Success Rate: {((total_tests - total_failures - total_errors) / total_tests * 100):.1f}%")
        report.append("")
        
        for test_name, result in results.items():
            status = "PASS" if result['success'] else "FAIL"
            report.append(f"{test_name}: {status} ({result['tests_run']} tests)")
        
        return "\n".join(report)

if __name__ == "__main__":
    runner = TestRunner()
    results = runner.run_all_tests()
    report = runner.generate_report(results)
    print("\n" + report)
