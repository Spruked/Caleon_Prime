"""
Memory Vault Module: Stores and retrieves memories/decisions.
"""
import logging
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MemoryVault:
    def __init__(self, vault_path="memory_vault.json"):
        self.vault_path = vault_path
        self.memories = self._load_memories()

    def _load_memories(self):
        if os.path.exists(self.vault_path):
            try:
                with open(self.vault_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load memories: {e}")
        return {}

    def _save_memories(self):
        try:
            with open(self.vault_path, "w", encoding="utf-8") as f:
                json.dump(self.memories, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save memories: {e}")

    def store_memory(self, key, data):
        """
        Store a memory.
        Args:
            key (str): Memory key
            data (dict): Memory data
        """
        self.memories[key] = data
        self._save_memories()
        logger.info(f"Stored memory: {key}")

    def retrieve_memory(self, key):
        """
        Retrieve a memory.
        Args:
            key (str): Memory key
        Returns:
            dict or None: Memory data
        """
        return self.memories.get(key)

    def search_memories(self, query):
        """
        Search memories by key containing query.
        """
        return {k: v for k, v in self.memories.items() if query in k}

    def get_signal(self):
        """
        Generate a signal for the signal translator.
        Returns:
            dict: Raw signal data
        """
        confidence = len(self.memories) / 100.0  # Simple confidence based on memory count
        return {"confidence": min(confidence, 1.0)}
