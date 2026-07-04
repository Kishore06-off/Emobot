import asyncio
import unittest
import time
import json
import os
import sys
from typing import Dict, List, Optional, Any, Callable, Type
from dataclasses import dataclass
from unittest.mock import Mock, patch, AsyncMock
from emobot.logger import logger

@dataclass
class TestResult:
    test_name: str
    passed: bool
    duration: float
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class TestSuite:
    name: str
    tests: List[Callable]
    setup: Optional[Callable] = None
    teardown: Optional[Callable] = None
    results: List[TestResult] = None

class RobustTestFramework:
    """Comprehensive testing framework for Emobot robustness"""
    
    def __init__(self):
        self.test_suites: Dict[str, TestSuite] = {}
        self.global_setup: List[Callable] = []
        self.global_teardown: List[Callable] = []
        self.test_results: List[TestResult] = []
        self.mock_data: Dict[str, Any] = {}
        self.test_environment = "test"
        
        # Load test configuration
        self._setup_test_environment()
        self._register_default_tests()
    
    def _setup_test_environment(self):
        """Setup test environment"""
        # Set test environment variables
        os.environ["EMOBOT_LOG_LEVEL"] = "DEBUG"
        os.environ["EMOBOT_DB_PATH"] = "./test_data"
        os.environ["GROQ_API_KEY"] = "test_key"
        
        # Create test directories
        test_dirs = ["./test_data", "./test_data/backups", "./test_logs"]
        for directory in test_dirs:
            os.makedirs(directory, exist_ok=True)
        
        logger.info("Test environment setup completed")
    
    def _register_default_tests(self):
        """Register default test suites"""
        self.register_test_suite("error_handling", self._get_error_handling_tests())
        self.register_test_suite("circuit_breaker", self._get_circuit_breaker_tests())
        self.register_test_suite("input_validation", self._get_input_validation_tests())
        self.register_test_suite("retry_mechanism", self._get_retry_tests())
        self.register_test_suite("monitoring", self._get_monitoring_tests())
        self.register_test_suite("backup_recovery", self._get_backup_tests())
        self.register_test_suite("security", self._get_security_tests())
        self.register_test_suite("performance", self._get_performance_tests())
    
    def register_test_suite(self, name: str, tests: List[Callable], 
                           setup: Optional[Callable] = None, 
                           teardown: Optional[Callable] = None):
        """Register a test suite"""
        self.test_suites[name] = TestSuite(
            name=name,
            tests=tests,
            setup=setup,
            teardown=teardown,
            results=[]
        )
        logger.debug(f"Registered test suite: {name}")
    
    def register_global_setup(self, setup_func: Callable):
        """Register global setup function"""
        self.global_setup.append(setup_func)
    
    def register_global_teardown(self, teardown_func: Callable):
        """Register global teardown function"""
        self.global_teardown.append(teardown_func)
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all test suites"""
        logger.info("Starting comprehensive test suite")
        start_time = time.time()
        
        # Run global setup
        for setup_func in self.global_setup:
            try:
                if asyncio.iscoroutinefunction(setup_func):
                    await setup_func()
                else:
                    setup_func()
            except Exception as e:
                logger.error(f"Global setup failed: {e}")
        
        # Run all test suites
        suite_results = {}
        total_tests = 0
        total_passed = 0
        total_failed = 0
        
        for suite_name, suite in self.test_suites.items():
            logger.info(f"Running test suite: {suite_name}")
            suite_result = await self._run_test_suite(suite)
            suite_results[suite_name] = suite_result
            
            total_tests += suite_result["total_tests"]
            total_passed += suite_result["passed"]
            total_failed += suite_result["failed"]
        
        # Run global teardown
        for teardown_func in self.global_teardown:
            try:
                if asyncio.iscoroutinefunction(teardown_func):
                    await teardown_func()
                else:
                    teardown_func()
            except Exception as e:
                logger.error(f"Global teardown failed: {e}")
        
        duration = time.time() - start_time
        
        # Generate final report
        final_report = {
            "total_tests": total_tests,
            "passed": total_passed,
            "failed": total_failed,
            "success_rate": (total_passed / total_tests * 100) if total_tests > 0 else 0,
            "duration": duration,
            "suite_results": suite_results,
            "timestamp": time.time()
        }
        
        logger.info(f"Test suite completed: {total_passed}/{total_tests} passed ({final_report['success_rate']:.1f}%)")
        return final_report
    
    async def _run_test_suite(self, suite: TestSuite) -> Dict[str, Any]:
        """Run a single test suite"""
        suite_start_time = time.time()
        suite_results = []
        
        # Run suite setup
        if suite.setup:
            try:
                if asyncio.iscoroutinefunction(suite.setup):
                    await suite.setup()
                else:
                    suite.setup()
            except Exception as e:
                logger.error(f"Suite setup failed for {suite.name}: {e}")
                return {
                    "total_tests": 0,
                    "passed": 0,
                    "failed": 0,
                    "duration": time.time() - suite_start_time,
                    "results": []
                }
        
        # Run individual tests
        for test_func in suite.tests:
            result = await self._run_single_test(test_func, suite.name)
            suite_results.append(result)
            suite.results.append(result)
        
        # Run suite teardown
        if suite.teardown:
            try:
                if asyncio.iscoroutinefunction(suite.teardown):
                    await suite.teardown()
                else:
                    suite.teardown()
            except Exception as e:
                logger.error(f"Suite teardown failed for {suite.name}: {e}")
        
        # Calculate suite statistics
        passed = sum(1 for r in suite_results if r.passed)
        failed = len(suite_results) - passed
        
        return {
            "total_tests": len(suite_results),
            "passed": passed,
            "failed": failed,
            "duration": time.time() - suite_start_time,
            "results": suite_results
        }
    
    async def _run_single_test(self, test_func: Callable, suite_name: str) -> TestResult:
        """Run a single test"""
        test_name = f"{suite_name}.{test_func.__name__}"
        start_time = time.time()
        
        try:
            # Run the test
            if asyncio.iscoroutinefunction(test_func):
                await test_func()
            else:
                test_func()
            
            duration = time.time() - start_time
            result = TestResult(
                test_name=test_name,
                passed=True,
                duration=duration
            )
            
            logger.debug(f"✓ {test_name} ({duration:.3f}s)")
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            result = TestResult(
                test_name=test_name,
                passed=False,
                duration=duration,
                error_message=str(e)
            )
            
            logger.error(f"✗ {test_name} ({duration:.3f}s): {e}")
            return result
    
    # Test suites
    def _get_error_handling_tests(self) -> List[Callable]:
        """Get error handling tests"""
        async def test_error_categorization():
            from error_handler import ErrorHandler, ErrorCategory, ErrorSeverity
            
            handler = ErrorHandler()
            
            # Test network error categorization
            network_error = ConnectionError("Connection timeout")
            category = handler._categorize_error(network_error)
            assert category == ErrorCategory.NETWORK, f"Expected NETWORK, got {category}"
            
            # Test database error categorization
            db_error = Exception("SQLite database locked")
            category = handler._categorize_error(db_error)
            assert category == ErrorCategory.DATABASE, f"Expected DATABASE, got {category}"
        
        async def test_error_recovery():
            from error_handler import ErrorHandler, ErrorCategory, ErrorSeverity, RobustError
            
            handler = ErrorHandler()
            
            # Test validation error recovery (should succeed)
            validation_error = RobustError("Invalid input", ErrorCategory.VALIDATION)
            recovered = handler.handle_error(validation_error)
            assert recovered, "Validation error should be recoverable"
        
        async def test_error_statistics():
            from error_handler import global_error_handler
            
            # Generate some errors
            global_error_handler.handle_error(Exception("Test error 1"))
            global_error_handler.handle_error(Exception("Test error 2"))
            
            stats = global_error_handler.get_error_statistics()
            assert stats["total_errors"] >= 2, "Should have at least 2 errors"
        
        return [test_error_categorization, test_error_recovery, test_error_statistics]
    
    def _get_circuit_breaker_tests(self) -> List[Callable]:
        """Get circuit breaker tests"""
        async def test_circuit_breaker_states():
            from circuit_breaker import CircuitBreaker, CircuitState, CircuitBreakerConfig
            
            config = CircuitBreakerConfig(failure_threshold=2, recovery_timeout=1.0)
            cb = CircuitBreaker("test", config)
            
            # Initial state should be closed
            assert cb.state == CircuitState.CLOSED
            
            # Simulate failures
            for i in range(2):
                try:
                    await cb.call(lambda: (_ for _ in ()).throw(Exception("Test failure")))
                except Exception:
                    pass
            
            # Should be open now
            assert cb.state == CircuitState.OPEN
        
        async def test_circuit_breaker_recovery():
            from circuit_breaker import CircuitBreaker, CircuitState, CircuitBreakerConfig
            
            config = CircuitBreakerConfig(failure_threshold=1, recovery_timeout=0.1)
            cb = CircuitBreaker("test", config)
            
            # Trigger circuit breaker
            try:
                await cb.call(lambda: (_ for _ in ()).throw(Exception("Test failure")))
            except Exception:
                pass
            
            assert cb.state == CircuitState.OPEN
            
            # Wait for recovery timeout
            await asyncio.sleep(0.2)
            
            # Should transition to half-open on next call
            try:
                await cb.call(lambda: "success")
            except Exception:
                pass
        
        return [test_circuit_breaker_states, test_circuit_breaker_recovery]
    
    def _get_input_validation_tests(self) -> List[Callable]:
        """Get input validation tests"""
        async def test_sql_injection_detection():
            from input_validator import InputValidator, ValidationLevel, ThreatLevel
            
            validator = InputValidator(ValidationLevel.MODERATE)
            
            # Test SQL injection detection
            malicious_input = "'; DROP TABLE users; --"
            result = validator.validate_text_input(malicious_input)
            
            assert not result.is_valid, "SQL injection should be detected"
            assert result.threat_level == ThreatLevel.CRITICAL
        
        async def test_xss_detection():
            from input_validator import InputValidator, ValidationLevel, ThreatLevel
            
            validator = InputValidator(ValidationLevel.MODERATE)
            
            # Test XSS detection
            malicious_input = "<script>alert('xss')</script>"
            result = validator.validate_text_input(malicious_input)
            
            assert not result.is_valid, "XSS should be detected"
            assert result.threat_level == ThreatLevel.HIGH
        
        async def test_input_sanitization():
            from input_validator import InputValidator, ValidationLevel
            
            validator = InputValidator(ValidationLevel.STRICT)
            
            # Test input sanitization
            dirty_input = "Hello <script>alert('xss')</script> World!"
            result = validator.validate_text_input(dirty_input)
            
            assert result.sanitized_data is not None
            assert "<script>" not in result.sanitized_data
        
        return [test_sql_injection_detection, test_xss_detection, test_input_sanitization]
    
    def _get_retry_tests(self) -> List[Callable]:
        """Get retry mechanism tests"""
        async def test_exponential_backoff():
            from retry_manager import RetryManager, RetryConfig, BackoffStrategy
            
            manager = RetryManager()
            config = RetryConfig(
                max_attempts=3,
                base_delay=0.1,
                backoff_strategy=BackoffStrategy.EXPONENTIAL,
                backoff_multiplier=2.0
            )
            
            # Test delay calculation
            delay_1 = manager.calculate_delay(1, config)
            delay_2 = manager.calculate_delay(2, config)
            delay_3 = manager.calculate_delay(3, config)
            
            assert delay_1 == 0.1, f"Expected 0.1, got {delay_1}"
            assert delay_2 == 0.2, f"Expected 0.2, got {delay_2}"
            assert delay_3 == 0.4, f"Expected 0.4, got {delay_3}"
        
        async def test_retry_success():
            from retry_manager import RetryManager, RetryConfig
            
            manager = RetryManager()
            config = RetryConfig(max_attempts=3, base_delay=0.1)
            
            call_count = 0
            
            async def failing_function():
                nonlocal call_count
                call_count += 1
                if call_count < 2:
                    raise Exception("Temporary failure")
                return "success"
            
            result = await manager.execute_with_retry(failing_function, config=config)
            
            assert result == "success", "Retry should eventually succeed"
            assert call_count == 2, f"Expected 2 calls, got {call_count}"
        
        return [test_exponential_backoff, test_retry_success]
    
    def _get_monitoring_tests(self) -> List[Callable]:
        """Get monitoring system tests"""
        async def test_metric_recording():
            from monitoring_system import MonitoringSystem, MetricType
            
            monitoring = MonitoringSystem()
            
            # Test metric recording
            monitoring.record_metric("test_metric", 42.0)
            
            summary = monitoring.get_metrics_summary()
            assert "test_metric" in summary
            assert summary["test_metric"]["latest_value"] == 42.0
        
        async def test_alert_creation():
            from monitoring_system import MonitoringSystem, AlertLevel
            
            monitoring = MonitoringSystem()
            
            # Test alert creation
            monitoring.create_alert("test_alert", AlertLevel.WARNING, "Test warning")
            
            summary = monitoring.get_alerts_summary()
            assert summary["total_alerts"] >= 1
            assert summary["active_alerts"] >= 1
        
        return [test_metric_recording, test_alert_creation]
    
    def _get_backup_tests(self) -> List[Callable]:
        """Get backup and recovery tests"""
        async def test_backup_creation():
            from backup_manager import BackupManager
            
            backup_mgr = BackupManager()
            
            # Test backup creation
            backup_path = await backup_mgr.create_backup("test_backup")
            
            assert backup_path is not None
            assert os.path.exists(backup_path)
        
        async def test_backup_listing():
            from backup_manager import BackupManager
            
            backup_mgr = BackupManager()
            
            # Create a test backup first
            await backup_mgr.create_backup("test_backup")
            
            # List backups
            backups = backup_mgr.list_backups()
            
            assert len(backups) >= 1
            assert any("test_backup" in b["name"] for b in backups)
        
        return [test_backup_creation, test_backup_listing]
    
    def _get_security_tests(self) -> List[Callable]:
        """Get security tests"""
        async def test_ip_blocking():
            from security_manager import SecurityManager
            
            security = SecurityManager()
            
            # Test IP blocking
            test_ip = "192.168.1.100"
            security.block_ip(test_ip, duration=1)
            
            assert security.is_ip_blocked(test_ip), "IP should be blocked"
        
        async def test_rate_limiting():
            from security_manager import SecurityManager
            
            security = SecurityManager()
            
            # Test rate limiting
            test_ip = "192.168.1.101"
            
            # Exceed rate limit
            for i in range(150):  # Exceed default limit of 100
                security.check_rate_limit(test_ip)
            
            # Should be blocked now
            assert not security.check_rate_limit(test_ip), "Should be rate limited"
        
        async def test_password_hashing():
            from security_manager import SecurityManager
            
            security = SecurityManager()
            
            # Test password hashing
            password = "test_password_123"
            hashed = security.hash_password(password)
            
            assert hashed != password, "Hashed password should be different"
            assert "$" in hashed, "Hashed password should contain salt separator"
            
            # Test password verification
            assert security.verify_password(password, hashed), "Password verification should succeed"
            assert not security.verify_password("wrong_password", hashed), "Wrong password should fail"
        
        return [test_ip_blocking, test_rate_limiting, test_password_hashing]
    
    def _get_performance_tests(self) -> List[Callable]:
        """Get performance tests"""
        async def test_performance_monitoring():
            from performance_monitor import PerformanceMonitor
            
            monitor = PerformanceMonitor()
            
            # Test metric recording
            monitor.record_performance_metric("test_operation", 1.0, duration=0.5)
            
            assert "test_operation" in monitor.metrics
            assert len(monitor.metrics["test_operation"]) > 0
        
        async def test_function_profiling():
            from performance_monitor import PerformanceMonitor
            
            monitor = PerformanceMonitor()
            
            # Test function profiling
            monitor.update_function_profile("test_function", 0.1, memory_usage=1024*1024)
            
            assert "test_function" in monitor.profiles
            profile = monitor.profiles["test_function"]
            assert profile.total_calls == 1
            assert profile.avg_duration == 0.1
        
        return [test_performance_monitoring, test_function_profiling]
    
    def generate_test_report(self, results: Dict[str, Any]) -> str:
        """Generate a formatted test report"""
        report = []
        report.append("=" * 60)
        report.append("EMOBOT ROBUSTNESS TEST REPORT")
        report.append("=" * 60)
        report.append(f"Total Tests: {results['total_tests']}")
        report.append(f"Passed: {results['passed']}")
        report.append(f"Failed: {results['failed']}")
        report.append(f"Success Rate: {results['success_rate']:.1f}%")
        report.append(f"Duration: {results['duration']:.2f}s")
        report.append("")
        
        # Suite results
        for suite_name, suite_result in results['suite_results'].items():
            report.append(f"SUITE: {suite_name.upper()}")
            report.append(f"  Tests: {suite_result['total_tests']}")
            report.append(f"  Passed: {suite_result['passed']}")
            report.append(f"  Failed: {suite_result['failed']}")
            report.append(f"  Duration: {suite_result['duration']:.2f}s")
            
            # Failed tests
            failed_tests = [r for r in suite_result['results'] if not r.passed]
            if failed_tests:
                report.append("  Failed Tests:")
                for test in failed_tests:
                    report.append(f"    ✗ {test.test_name}: {test.error_message}")
            
            report.append("")
        
        return "\n".join(report)

# Global test framework
test_framework = RobustTestFramework()

# Convenience function for running tests
async def run_robustness_tests() -> Dict[str, Any]:
    """Run all robustness tests"""
    return await test_framework.run_all_tests()

# Test decorators
def robust_test(test_suite: str):
    """Decorator to mark function as a robustness test"""
    def decorator(func):
        func._test_suite = test_suite
        return func
    return decorator
