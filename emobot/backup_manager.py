import asyncio
import os
import json
import shutil
import time
import zipfile
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
from emobot.logger import logger
from emobot.config_validator import config_validator

class BackupManager:
    """Comprehensive backup and recovery system"""
    
    def __init__(self):
        self.backup_dir = None
        self.backup_schedule = None
        self.max_backups = 10
        self.compression_enabled = True
        self.backup_types = {
            "sessions": True,
            "episodes": True,
            "long_term_memory": True,
            "configuration": True,
            "logs": False
        }
        self._setup_backup_directory()
    
    def _setup_backup_directory(self):
        """Setup backup directory"""
        base_dir = config_validator.get_config_value("EMOBOT_DB_PATH", "./data")
        self.backup_dir = os.path.join(base_dir, "backups")
        
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir, exist_ok=True)
            logger.info(f"Created backup directory: {self.backup_dir}")
    
    async def create_backup(self, backup_name: Optional[str] = None) -> str:
        """Create a complete system backup"""
        if backup_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"backup_{timestamp}"
        
        backup_path = os.path.join(self.backup_dir, backup_name)
        temp_path = f"{backup_path}_temp"
        
        try:
            logger.info(f"Starting backup: {backup_name}")
            start_time = time.time()
            
            # Create temporary backup directory
            os.makedirs(temp_path, exist_ok=True)
            
            # Backup different data types
            backup_tasks = []
            
            if self.backup_types["sessions"]:
                backup_tasks.append(self._backup_sessions(temp_path))
            
            if self.backup_types["episodes"]:
                backup_tasks.append(self._backup_episodes(temp_path))
            
            if self.backup_types["long_term_memory"]:
                backup_tasks.append(self._backup_long_term_memory(temp_path))
            
            if self.backup_types["configuration"]:
                backup_tasks.append(self._backup_configuration(temp_path))
            
            if self.backup_types["logs"]:
                backup_tasks.append(self._backup_logs(temp_path))
            
            # Run all backup tasks
            await asyncio.gather(*backup_tasks)
            
            # Create backup metadata
            metadata = {
                "backup_name": backup_name,
                "created_at": time.time(),
                "created_at_readable": datetime.now().isoformat(),
                "backup_types": {k: v for k, v in self.backup_types.items() if v},
                "compression_enabled": self.compression_enabled,
                "backup_size": self._calculate_directory_size(temp_path)
            }
            
            with open(os.path.join(temp_path, "backup_metadata.json"), "w") as f:
                json.dump(metadata, f, indent=2)
            
            # Compress if enabled
            if self.compression_enabled:
                await self._compress_backup(temp_path, backup_path)
                shutil.rmtree(temp_path)
                backup_path += ".zip"
            else:
                shutil.move(temp_path, backup_path)
            
            # Cleanup old backups
            await self._cleanup_old_backups()
            
            duration = time.time() - start_time
            logger.info(f"Backup completed: {backup_name} in {duration:.2f}s")
            
            return backup_path
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            # Cleanup temporary directory
            if os.path.exists(temp_path):
                shutil.rmtree(temp_path)
            raise
    
    async def _backup_sessions(self, backup_path: str):
        """Backup session data"""
        try:
            sessions_dir = os.path.join(backup_path, "sessions")
            os.makedirs(sessions_dir, exist_ok=True)
            
            # Export session statistics
            from session_manager import session_manager
            session_stats = session_manager.get_session_stats()
            
            with open(os.path.join(sessions_dir, "session_stats.json"), "w") as f:
                json.dump(session_stats, f, indent=2)
            
            logger.debug("Session data backed up")
            
        except Exception as e:
            logger.error(f"Failed to backup sessions: {e}")
            raise
    
    async def _backup_episodes(self, backup_path: str):
        """Backup episodic memory data"""
        try:
            episodes_dir = os.path.join(backup_path, "episodes")
            os.makedirs(episodes_dir, exist_ok=True)
            
            # Find and copy episode databases
            base_dir = config_validator.get_config_value("EMOBOT_DB_PATH", "./data")
            
            # Look for episode databases
            for root, dirs, files in os.walk(base_dir):
                for file in files:
                    if file == "episodes.db":
                        src_path = os.path.join(root, file)
                        rel_path = os.path.relpath(src_path, base_dir)
                        dst_path = os.path.join(episodes_dir, rel_path)
                        
                        # Create destination directory
                        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                        shutil.copy2(src_path, dst_path)
            
            logger.debug("Episodes data backed up")
            
        except Exception as e:
            logger.error(f"Failed to backup episodes: {e}")
            raise
    
    async def _backup_long_term_memory(self, backup_path: str):
        """Backup long-term memory data"""
        try:
            ltm_dir = os.path.join(backup_path, "long_term_memory")
            os.makedirs(ltm_dir, exist_ok=True)
            
            # Find and copy long-term memory files
            base_dir = config_validator.get_config_value("EMOBOT_DB_PATH", "./data")
            
            ltm_files = ["long_term_memory.json"]
            for file in ltm_files:
                src_path = os.path.join(base_dir, file)
                if os.path.exists(src_path):
                    dst_path = os.path.join(ltm_dir, file)
                    shutil.copy2(src_path, dst_path)
            
            logger.debug("Long-term memory data backed up")
            
        except Exception as e:
            logger.error(f"Failed to backup long-term memory: {e}")
            raise
    
    async def _backup_configuration(self, backup_path: str):
        """Backup configuration files"""
        try:
            config_dir = os.path.join(backup_path, "configuration")
            os.makedirs(config_dir, exist_ok=True)
            
            # Backup .env file
            env_path = ".env"
            if os.path.exists(env_path):
                shutil.copy2(env_path, os.path.join(config_dir, ".env"))
            
            # Backup configuration files
            config_files = [
                "requirements.txt",
                "package.json"
            ]
            
            for file in config_files:
                if os.path.exists(file):
                    shutil.copy2(file, os.path.join(config_dir, file))
            
            logger.debug("Configuration backed up")
            
        except Exception as e:
            logger.error(f"Failed to backup configuration: {e}")
            raise
    
    async def _backup_logs(self, backup_path: str):
        """Backup log files"""
        try:
            logs_dir = os.path.join(backup_path, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            
            # Find log files
            log_file = config_validator.get_config_value("EMOBOT_LOG_FILE", None)
            if log_file and os.path.exists(log_file):
                shutil.copy2(log_file, os.path.join(logs_dir, os.path.basename(log_file)))
            
            logger.debug("Log files backed up")
            
        except Exception as e:
            logger.error(f"Failed to backup logs: {e}")
            raise
    
    async def _compress_backup(self, source_path: str, target_path: str):
        """Compress backup directory"""
        """Compress backup directory into ZIP file"""
        with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(source_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, source_path)
                    zipf.write(file_path, arcname)
    
    def _calculate_directory_size(self, directory: str) -> int:
        """Calculate total size of directory"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(directory):
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                total_size += os.path.getsize(file_path)
        return total_size
    
    async def _cleanup_old_backups(self):
        """Remove old backups keeping only the most recent ones"""
        try:
            backups = []
            
            # List all backup files/directories
            for item in os.listdir(self.backup_dir):
                item_path = os.path.join(self.backup_dir, item)
                
                if os.path.isdir(item_path) or (item.endswith(".zip") and os.path.isfile(item_path)):
                    # Get creation time
                    if item.endswith(".zip"):
                        # Check for metadata in ZIP
                        try:
                            with zipfile.ZipFile(item_path, 'r') as zipf:
                                if "backup_metadata.json" in zipf.namelist():
                                    metadata_content = zipf.read("backup_metadata.json")
                                    metadata = json.loads(metadata_content.decode())
                                    created_at = metadata["created_at"]
                                else:
                                    created_at = os.path.getctime(item_path)
                        except:
                            created_at = os.path.getctime(item_path)
                    else:
                        # Directory backup
                        metadata_path = os.path.join(item_path, "backup_metadata.json")
                        if os.path.exists(metadata_path):
                            with open(metadata_path, 'r') as f:
                                metadata = json.load(f)
                            created_at = metadata["created_at"]
                        else:
                            created_at = os.path.getctime(item_path)
                    
                    backups.append((item_path, created_at))
            
            # Sort by creation time (newest first)
            backups.sort(key=lambda x: x[1], reverse=True)
            
            # Remove old backups
            if len(backups) > self.max_backups:
                for backup_path, _ in backups[self.max_backups:]:
                    try:
                        if os.path.isdir(backup_path):
                            shutil.rmtree(backup_path)
                        else:
                            os.remove(backup_path)
                        logger.info(f"Removed old backup: {os.path.basename(backup_path)}")
                    except Exception as e:
                        logger.error(f"Failed to remove old backup {backup_path}: {e}")
            
        except Exception as e:
            logger.error(f"Error during backup cleanup: {e}")
    
    async def restore_backup(self, backup_path: str) -> bool:
        """Restore system from backup"""
        try:
            logger.info(f"Starting restore from: {backup_path}")
            start_time = time.time()
            
            # Determine if backup is compressed
            if backup_path.endswith(".zip"):
                temp_extract_path = f"{backup_path}_extract"
                os.makedirs(temp_extract_path, exist_ok=True)
                
                # Extract ZIP
                with zipfile.ZipFile(backup_path, 'r') as zipf:
                    zipf.extractall(temp_extract_path)
                
                restore_path = temp_extract_path
            else:
                restore_path = backup_path
            
            # Load backup metadata
            metadata_path = os.path.join(restore_path, "backup_metadata.json")
            if not os.path.exists(metadata_path):
                logger.error("Backup metadata not found")
                return False
            
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            
            logger.info(f"Restoring backup from {metadata['created_at_readable']}")
            
            # Restore different data types
            if metadata["backup_types"].get("sessions", False):
                await self._restore_sessions(restore_path)
            
            if metadata["backup_types"].get("episodes", False):
                await self._restore_episodes(restore_path)
            
            if metadata["backup_types"].get("long_term_memory", False):
                await self._restore_long_term_memory(restore_path)
            
            if metadata["backup_types"].get("configuration", False):
                await self._restore_configuration(restore_path)
            
            # Cleanup temporary extraction
            if backup_path.endswith(".zip"):
                shutil.rmtree(temp_extract_path)
            
            duration = time.time() - start_time
            logger.info(f"Restore completed in {duration:.2f}s")
            
            return True
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False
    
    async def _restore_sessions(self, backup_path: str):
        """Restore session data"""
        # Note: Active sessions cannot be restored, but we can restore statistics
        sessions_dir = os.path.join(backup_path, "sessions")
        if os.path.exists(sessions_dir):
            logger.info("Session data found (active sessions cannot be restored)")
    
    async def _restore_episodes(self, backup_path: str):
        """Restore episodic memory"""
        episodes_dir = os.path.join(backup_path, "episodes")
        if os.path.exists(episodes_dir):
            base_dir = config_validator.get_config_value("EMOBOT_DB_PATH", "./data")
            
            # Copy episode databases back
            for root, dirs, files in os.walk(episodes_dir):
                for file in files:
                    src_path = os.path.join(root, file)
                    dst_path = os.path.join(base_dir, os.path.relpath(src_path, episodes_dir))
                    
                    # Create destination directory
                    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                    shutil.copy2(src_path, dst_path)
            
            logger.info("Episodes data restored")
    
    async def _restore_long_term_memory(self, backup_path: str):
        """Restore long-term memory"""
        ltm_dir = os.path.join(backup_path, "long_term_memory")
        if os.path.exists(ltm_dir):
            base_dir = config_validator.get_config_value("EMOBOT_DB_PATH", "./data")
            
            # Copy long-term memory files back
            for file in os.listdir(ltm_dir):
                src_path = os.path.join(ltm_dir, file)
                dst_path = os.path.join(base_dir, file)
                shutil.copy2(src_path, dst_path)
            
            logger.info("Long-term memory restored")
    
    async def _restore_configuration(self, backup_path: str):
        """Restore configuration"""
        config_dir = os.path.join(backup_path, "configuration")
        if os.path.exists(config_dir):
            # Restore .env file
            env_backup = os.path.join(config_dir, ".env")
            if os.path.exists(env_backup):
                shutil.copy2(env_backup, ".env")
                logger.info("Configuration restored")
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """List all available backups"""
        backups = []
        
        for item in os.listdir(self.backup_dir):
            item_path = os.path.join(self.backup_dir, item)
            
            if os.path.isdir(item_path) or (item.endswith(".zip") and os.path.isfile(item_path)):
                # Get backup metadata
                metadata = None
                
                if item.endswith(".zip"):
                    try:
                        with zipfile.ZipFile(item_path, 'r') as zipf:
                            if "backup_metadata.json" in zipf.namelist():
                                metadata_content = zipf.read("backup_metadata.json")
                                metadata = json.loads(metadata_content.decode())
                    except Exception as e:
                        logger.error(f"Failed to read metadata from zip {item_path}: {e}")
                else:
                    metadata_path = os.path.join(item_path, "backup_metadata.json")
                    if os.path.exists(metadata_path):
                        with open(metadata_path, 'r') as f:
                            metadata = json.load(f)
                
                if metadata:
                    backups.append({
                        "name": metadata["backup_name"],
                        "path": item_path,
                        "created_at": metadata["created_at"],
                        "created_at_readable": metadata["created_at_readable"],
                        "size": metadata.get("backup_size", 0),
                        "backup_types": metadata.get("backup_types", {}),
                        "compression": metadata.get("compression_enabled", False)
                    })
        
        # Sort by creation time (newest first)
        backups.sort(key=lambda x: x["created_at"], reverse=True)
        return backups
    
    def schedule_backup(self, interval_hours: int = 24):
        """Schedule automatic backups"""
        async def backup_scheduler():
            while True:
                try:
                    await asyncio.sleep(interval_hours * 3600)
                    await self.create_backup()
                except Exception as e:
                    logger.error(f"Scheduled backup failed: {e}")
        
        asyncio.create_task(backup_scheduler())
        logger.info(f"Scheduled automatic backups every {interval_hours} hours")

# Global backup manager
backup_manager = BackupManager()
