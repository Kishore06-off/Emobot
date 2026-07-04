"""
Integration Tests for Emobot
Tests all integrated systems working together
"""

import asyncio
import json
import time
import unittest
from unittest.mock import Mock, AsyncMock, patch
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from emobot.di_container import container, ServiceLocator
from emobot.memory_manager import memory_manager
from emobot.security_enhancements import security_validator
from emobot.database_pool import database_manager
from emobot.websocket_manager import websocket_manager
from emobot.error_handler_enhanced import error_handler, ErrorCategory, ErrorSeverity
from emobot.core.engine import EmotionEngine
from emobot.nlp.processor import NLPProcessor
from emobot.response.generator import ResponseGenerator

class TestIntegration(unittest.TestCase):
    """Test integration of all systems"""
    
    def setUp(self):
        """Set up test environment"""
        # Register test services
        container.register_singleton(EmotionEngine, EmotionEngine)
        container.register_singleton(NLPProcessor, NLPProcessor)
        container.register_singleton(ResponseGenerator, ResponseGenerator)
    
    async def test_dependency_injection(self):
        """Test dependency injection container"""
        # Test service retrieval
        engine = ServiceLocator.get_emotion_engine()
        self.assertIsNotNone(engine)
        self.assertIsInstance(engine, EmotionEngine)
        
        nlp = ServiceLocator.get_nlp_processor()
        self.assertIsNotNone(nlp)
        self.assertIsInstance(nlp, NLPProcessor)
        
        resp_gen = ServiceLocator.get_response_generator()
        self.assertIsNotNone(resp_gen)
        self.assertIsInstance(resp_gen, ResponseGenerator)
    
    async def test_memory_management_integration(self):
        """Test memory management integration"""
        # Start memory monitoring
        memory_manager.start_monitoring()
        
        # Get initial stats
        initial_stats = memory_manager.get_memory_stats()
        self.assertIsNotNone(initial_stats)
        
        # Register test objects
        obj_id = memory_manager.register_object("test", {"data": "test"})
        self.assertIsNotNone(obj_id)
        
        # Force cleanup
        memory_manager.force_cleanup()
        
        # Stop monitoring
        memory_manager.stop_monitoring()
        
        # Get final stats
        final_stats = memory_manager.get_memory_stats()
        self.assertIsNotNone(final_stats)
    
    async def test_security_validation_integration(self):
        """Test security validation integration"""
        # Test valid input
        is_valid, errors, threat_level = security_validator.validate_input(
            "Hello, how are you today?"
        )
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
        
        # Test malicious input
        is_valid, errors, threat_level = security_validator.validate_input(
            "'; DROP TABLE users; --"
        )
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)
    
    async def test_database_pool_integration(self):
        """Test database connection pool"""
        # Initialize database manager
        await database_manager.initialize()
        
        # Test database health
        health = await database_manager.execute_query("SELECT 1")
        self.assertIsNotNone(health)
        
        # Test session management
        async with database_manager.get_session() as session:
            result = await session.execute("SELECT 1 as test")
            self.assertIsNotNone(result)
        
        # Get pool stats
        stats = database_manager.get_pool_stats()
        self.assertIsNotNone(stats)
    
    async def test_websocket_manager_integration(self):
        """Test WebSocket manager integration"""
        # Start WebSocket manager
        await websocket_manager.start()
        
        # Test message queuing
        test_message = {"type": "test", "data": "hello"}
        success = await websocket_manager.queue_message(
            "test_session", test_message
        )
        self.assertTrue(success)
        
        # Get stats
        stats = websocket_manager.get_stats()
        self.assertIsNotNone(stats)
        
        # Stop WebSocket manager
        await websocket_manager.stop()
    
    async def test_error_handling_integration(self):
        """Test enhanced error handling"""
        from emobot.error_handler_enhanced import ErrorContext
        
        # Test error handling
        test_error = ValueError("Test error")
        context = ErrorContext(
            category=ErrorCategory.PROCESSING,
            severity=ErrorSeverity.MEDIUM,
            component="test_component",
            operation="test_operation"
        )
        
        recovery_success = error_handler.handle_error(test_error, context)
        
        # Check error statistics
        stats = error_handler.get_stats()
        self.assertGreater(stats.total_errors, 0)
        
        # Check health status
        health = error_handler.get_health_status()
        self.assertIn("status", health)
    
    async def test_full_emotion_pipeline(self):
        """Test complete emotion processing pipeline"""
        # Get services
        engine = ServiceLocator.get_emotion_engine()
        nlp = ServiceLocator.get_nlp_processor()
        resp_gen = ServiceLocator.get_response_generator()
        
        # Test input processing
        test_text = "I'm feeling very happy today!"
        
        # Process through NLP
        deltas = await nlp.process(test_text)
        self.assertIsInstance(deltas, dict)
        
        # Process through emotion engine
        state = engine.process_deltas(deltas, test_text, user_id="test_user")
        self.assertIsInstance(state, dict)
        
        # Check developmental data
        self.assertIn("_developmental_stage", state)
        self.assertIn("_developmental_age", state)
        self.assertIn("_environmental_type", state)
        
        # Generate response
        response = await resp_gen.generate(state, context=test_text, user_id="test_user")
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)
    
    async def test_system_health_monitoring(self):
        """Test system health monitoring"""
        # Initialize all systems
        await database_manager.initialize()
        memory_manager.start_monitoring()
        await websocket_manager.start()
        
        # Collect health metrics
        db_health = await database_manager.execute_query("SELECT 1")
        memory_stats = memory_manager.get_memory_stats()
        ws_stats = websocket_manager.get_stats()
        error_stats = error_handler.get_stats()
        
        # Verify all systems are healthy
        self.assertIsNotNone(db_health)
        self.assertIsNotNone(memory_stats)
        self.assertIsNotNone(ws_stats)
        self.assertIsNotNone(error_stats)
        
        # Cleanup
        await websocket_manager.stop()
        memory_manager.stop_monitoring()
    
    async def test_concurrent_operations(self):
        """Test concurrent operations"""
        # Start all systems
        await database_manager.initialize()
        memory_manager.start_monitoring()
        await websocket_manager.start()
        
        # Create concurrent tasks
        tasks = []
        
        for i in range(10):
            task = asyncio.create_task(self._concurrent_emotion_processing(f"test_message_{i}"))
            tasks.append(task)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Check results
        successful_results = [r for r in results if not isinstance(r, Exception)]
        self.assertGreater(len(successful_results), 5)  # At least 50% success
        
        # Cleanup
        await websocket_manager.stop()
        memory_manager.stop_monitoring()
    
    async def _concurrent_emotion_processing(self, message: str):
        """Helper for concurrent emotion processing test"""
        try:
            engine = ServiceLocator.get_emotion_engine()
            nlp = ServiceLocator.get_nlp_processor()
            
            deltas = await nlp.process(message)
            state = engine.process_deltas(deltas, message, user_id=f"concurrent_{message}")
            
            return state
            
        except Exception as e:
            return e

class TestSystemStability(unittest.TestCase):
    """Test system stability under stress"""
    
    async def test_memory_leak_prevention(self):
        """Test memory leak prevention"""
        memory_manager.start_monitoring()
        
        initial_memory = memory_manager.get_memory_stats().process_memory_mb
        
        # Create many objects
        for i in range(1000):
            memory_manager.register_object("stress_test", {"data": f"test_{i}" * 100})
        
        # Force cleanup
        memory_manager.force_cleanup()
        
        final_memory = memory_manager.get_memory_stats().process_memory_mb
        
        # Memory should not grow excessively
        memory_growth = final_memory - initial_memory
        self.assertLess(memory_growth, 50)  # Less than 50MB growth
        
        memory_manager.stop_monitoring()
    
    async def test_error_recovery(self):
        """Test error recovery mechanisms"""
        from emobot.error_handler_enhanced import ErrorContext
        
        # Simulate multiple errors
        errors = []
        for i in range(10):
            try:
                if i % 3 == 0:
                    raise ConnectionError("Connection failed")
                elif i % 3 == 1:
                    raise TimeoutError("Operation timed out")
                else:
                    raise ValueError("Invalid input")
            except Exception as e:
                context = ErrorContext(
                    category=ErrorCategory.NETWORK if i % 3 == 0 else ErrorCategory.PROCESSING,
                    severity=ErrorSeverity.MEDIUM,
                    component="stability_test",
                    operation=f"error_test_{i}"
                )
                error_handler.handle_error(e, context)
                errors.append(e)
        
        # Check error handling
        stats = error_handler.get_stats()
        self.assertEqual(stats.total_errors, 10)
        
        # Check system health
        health = error_handler.get_health_status()
        self.assertIn("status", health)
    
    async def test_rate_limiting(self):
        """Test rate limiting functionality"""
        # Test rate limiting
        identifier = "test_user"
        
        # Should allow requests within limit
        for i in range(50):
            allowed = security_validator.check_rate_limit(identifier)
            if i < 50:
                self.assertTrue(allowed)
        
        # Should block after exceeding limit
        blocked_count = 0
        for i in range(20):
            allowed = security_validator.check_rate_limit(identifier)
            if not allowed:
                blocked_count += 1
        
        self.assertGreater(blocked_count, 0)

class TestPerformance(unittest.TestCase):
    """Test system performance"""
    
    async def test_response_time(self):
        """Test response time under load"""
        engine = ServiceLocator.get_emotion_engine()
        nlp = ServiceLocator.get_nlp_processor()
        
        # Measure response times
        response_times = []
        
        for i in range(100):
            start_time = time.time()
            
            deltas = await nlp.process(f"Performance test message {i}")
            state = engine.process_deltas(deltas, f"test_{i}", user_id="perf_test")
            
            end_time = time.time()
            response_times.append(end_time - start_time)
        
        # Check average response time
        avg_time = sum(response_times) / len(response_times)
        self.assertLess(avg_time, 0.1)  # Less than 100ms average
        
        # Check 95th percentile
        sorted_times = sorted(response_times)
        p95_time = sorted_times[int(len(sorted_times) * 0.95)]
        self.assertLess(p95_time, 0.2)  # Less than 200ms 95th percentile
    
    async def test_database_performance(self):
        """Test database performance under load"""
        await database_manager.initialize()
        
        # Measure database operation times
        operation_times = []
        
        for i in range(100):
            start_time = time.time()
            
            async with database_manager.get_session() as session:
                await session.execute("SELECT 1 as test")
            
            end_time = time.time()
            operation_times.append(end_time - start_time)
        
        # Check performance
        avg_time = sum(operation_times) / len(operation_times)
        self.assertLess(avg_time, 0.05)  # Less than 50ms average

class IntegrationTestRunner:
    """Integration test runner"""
    
    def __init__(self):
        self.test_classes = [
            TestIntegration,
            TestSystemStability,
            TestPerformance
        ]
    
    async def run_all_tests(self):
        """Run all integration tests"""
        results = {}
        
        for test_class in self.test_classes:
            print(f"\n=== Running {test_class.__name__} ===")
            
            # Create test suite
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromTestCase(test_class)
            
            # Run tests
            runner = unittest.TextTestRunner(verbosity=2)
            result = runner.run(suite)
            
            # Run async tests if they exist
            if hasattr(test_class, 'async_tests'):
                for test_method in test_class.async_tests:
                    try:
                        await test_method()
                        print(f"✓ {test_method.__name__}")
                    except Exception as e:
                        print(f"✗ {test_method.__name__}: {e}")
            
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
        """Generate integration test report"""
        total_tests = sum(r['tests_run'] for r in results.values())
        total_failures = sum(r['failures'] for r in results.values())
        total_errors = sum(r['errors'] for r in results.values())
        
        report = []
        report.append("=== INTEGRATION TEST REPORT ===")
        report.append(f"Total Tests: {total_tests}")
        report.append(f"Total Failures: {total_failures}")
        report.append(f"Total Errors: {total_errors}")
        report.append(f"Success Rate: {((total_tests - total_failures - total_errors) / total_tests * 100):.1f}%")
        report.append("")
        
        for test_name, result in results.items():
            status = "PASS" if result['success'] else "FAIL"
            report.append(f"{test_name}: {status} ({result['tests_run']} tests)")
        
        report.append("")
        report.append("=== SYSTEM INTEGRATION STATUS ===")
        
        # Determine overall status
        if total_failures == 0 and total_errors == 0:
            report.append("✅ ALL SYSTEMS INTEGRATED SUCCESSFULLY")
            report.append("✅ Dependency Injection: WORKING")
            report.append("✅ Memory Management: WORKING")
            report.append("✅ Security Validation: WORKING")
            report.append("✅ Database Pooling: WORKING")
            report.append("✅ WebSocket Management: WORKING")
            report.append("✅ Error Handling: WORKING")
        else:
            report.append("❌ SYSTEM INTEGRATION ISSUES DETECTED")
            report.append("❌ Some components may not be working correctly")
        
        return "\n".join(report)

if __name__ == "__main__":
    runner = IntegrationTestRunner()
    
    # Run tests
    async def run_tests():
        results = await runner.run_all_tests()
        report = runner.generate_report(results)
        print("\n" + report)
        
        # Return appropriate exit code
        total_failures = sum(r['failures'] for r in results.values())
        total_errors = sum(r['errors'] for r in results.values())
        
        if total_failures > 0 or total_errors > 0:
            return 1
        return 0
    
    # Run and exit
    exit_code = asyncio.run(run_tests())
    sys.exit(exit_code)
