#!/usr/bin/env python3
"""
Smart Context Manager - Intelligent Context Management

Solves the context decay problem identified in research papers by implementing:
1. Decay Detection - Detects when information is decaying
2. Smart Compression - Compresses while preserving key information
3. Retrieval Augmentation - Retrieves relevant information from memory
4. Memory Synchronization - Synchronizes memory across levels

Usage:
    python scripts/context_manager.py detect-decay --current-round 45
    python scripts/context_manager.py compress --target-ratio 0.3
    python scripts/context_manager.py enhance --query "user preferences"
    python scripts/context_manager.py register --id "pref1" --type "user_preference" --content "use Feishu"
"""

import argparse
import json
import os
import sys
import time
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

# Context management directory
CONTEXT_DIR = Path(".dumate/context")
SESSION_MEMORY_FILE = CONTEXT_DIR / "session_memory.json"
INFO_REGISTRY_FILE = CONTEXT_DIR / "info_registry.json"
CONFIG_FILE = CONTEXT_DIR / "config.yaml"


# ==================== Decay Detector ====================


class Importance(Enum):
    """Information importance level"""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class InformationRecord:
    """Information record"""

    info_id: str
    info_type: str
    content: str
    position: int  # Position in context
    registered_round: int
    last_referenced_round: int
    reference_count: int
    importance: Importance


class DecayDetector:
    """Decay Detector - Detects when information is decaying"""

    def __init__(self, decay_threshold: int = 20):
        self.decay_threshold = decay_threshold
        self.info_registry: Dict[str, InformationRecord] = {}
        self._load_registry()

    def register_info(
        self,
        info_id: str,
        info_type: str,
        content: str,
        position: int = 0,
        current_round: int = 0,
    ):
        """Register information"""
        importance = self._calculate_importance(info_type, content)

        record = InformationRecord(
            info_id=info_id,
            info_type=info_type,
            content=content,
            position=position,
            registered_round=current_round,
            last_referenced_round=current_round,
            reference_count=0,
            importance=importance,
        )

        self.info_registry[info_id] = record
        self._save_registry()

        print(
            f"Registered: {info_id} (type: {info_type}, importance: {importance.value})"
        )

    def record_reference(self, info_id: str, current_round: int):
        """Record reference to information"""
        if info_id in self.info_registry:
            self.info_registry[info_id].last_referenced_round = current_round
            self.info_registry[info_id].reference_count += 1
            self._save_registry()

    def detect_decayed(self, current_round: int) -> List[Dict]:
        """Detect decayed information"""
        decayed = []

        for info_id, record in self.info_registry.items():
            rounds_since_ref = current_round - record.last_referenced_round

            # Determine decay threshold
            threshold = self.decay_threshold
            if record.importance == Importance.HIGH:
                threshold = self.decay_threshold // 2
            elif record.importance == Importance.MEDIUM:
                threshold = int(self.decay_threshold * 0.75)

            is_decayed = rounds_since_ref >= threshold

            if is_decayed:
                decayed.append(
                    {
                        "id": info_id,
                        "type": record.info_type,
                        "content": record.content[:100] + "..."
                        if len(record.content) > 100
                        else record.content,
                        "importance": record.importance.value,
                        "rounds_since_reference": rounds_since_ref,
                        "threshold": threshold,
                        "recommendation": self._get_recommendation(
                            record, rounds_since_ref
                        ),
                    }
                )

        return decayed

    def check_position(
        self, info_id: str, current_position: int, total_length: int
    ) -> Optional[str]:
        """Check if position is in danger zone (middle 40%)"""
        # Middle 40% zone is danger zone
        danger_start = int(total_length * 0.3)
        danger_end = int(total_length * 0.7)

        if danger_start <= current_position <= danger_end:
            return (
                f"⚠️ Position Warning: Information '{info_id}' is in context middle zone "
                f"({current_position}/{total_length}), may be ignored.\n"
                f"   Suggestion: Move to beginning or end to improve attention."
            )
        return None

    def get_refresh_list(self, current_round: int) -> List[str]:
        """Get list of information needing refresh"""
        decayed = self.detect_decayed(current_round)
        return [item["id"] for item in decayed if item["importance"] == "high"]

    def _calculate_importance(self, info_type: str, content: str) -> Importance:
        """Calculate importance level"""
        high_types = [
            "user_preference",
            "constraint",
            "goal",
            "critical_info",
            "decision",
        ]
        medium_types = ["state", "progress", "config"]

        if info_type in high_types:
            return Importance.HIGH
        elif info_type in medium_types:
            return Importance.MEDIUM
        else:
            return Importance.LOW

    def _get_recommendation(self, record: InformationRecord, rounds_since: int) -> str:
        """Get refresh recommendation"""
        if record.importance == Importance.HIGH:
            return "🔴 Restate immediately: High importance information is decaying"
        elif record.importance == Importance.MEDIUM:
            return "🟡 Consider restating: Medium importance information has decayed"
        else:
            return "🟢 Can ignore: Low importance information"

    def _load_registry(self):
        """Load registry from file"""
        if INFO_REGISTRY_FILE.exists():
            data = json.loads(INFO_REGISTRY_FILE.read_text(encoding="utf-8"))
            for item in data.get("records", []):
                self.info_registry[item["info_id"]] = InformationRecord(
                    info_id=item["info_id"],
                    info_type=item["info_type"],
                    content=item["content"],
                    position=item.get("position", 0),
                    registered_round=item.get("registered_round", 0),
                    last_referenced_round=item.get("last_referenced_round", 0),
                    reference_count=item.get("reference_count", 0),
                    importance=Importance(item.get("importance", "low")),
                )

    def _save_registry(self):
        """Save registry to file"""
        INFO_REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "records": [
                {
                    "info_id": r.info_id,
                    "info_type": r.info_type,
                    "content": r.content,
                    "position": r.position,
                    "registered_round": r.registered_round,
                    "last_referenced_round": r.last_referenced_round,
                    "reference_count": r.reference_count,
                    "importance": r.importance.value,
                }
                for r in self.info_registry.values()
            ]
        }

        INFO_REGISTRY_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def print_decay_report(self, current_round: int):
        """Print decay detection report"""
        decayed = self.detect_decayed(current_round)

        print(f"\n{'=' * 60}")
        print(f"Decay Detection Report")
        print(f"{'=' * 60}")
        print(f"Current Round: {current_round}")
        print(f"Registered Information: {len(self.info_registry)}")
        print(f"Decayed Information: {len(decayed)}")

        if decayed:
            print(f"\nDecayed Information:")
            for item in decayed:
                print(f"\n  [{item['importance'].upper()}] {item['id']}")
                print(f"    Type: {item['type']}")
                print(f"    Content: {item['content']}")
                print(
                    f"    Last Referenced: {item['rounds_since_reference']} rounds ago (threshold: {item['threshold']})"
                )
                print(f"    Recommendation: {item['recommendation']}")
        else:
            print(f"\n✅ No decayed information")

        print(f"{'=' * 60}\n")


# ==================== Smart Compressor ====================


class SmartCompressor:
    """Smart Compressor - Intelligently compresses context while preserving key information"""

    def __init__(self):
        self.priorities = {
            "decision": 100,
            "constraint": 95,
            "user_preference": 90,
            "error": 85,
            "code": 70,
            "conversation": 50,
            "general": 30,
        }

    def compress(self, items: List[Dict], target_ratio: float = 0.3) -> List[Dict]:
        """
        Smart compression

        Args:
            items: List of items to compress
            target_ratio: Target compression ratio

        Returns:
            Compressed item list
        """
        if not items:
            return []

        # Calculate target size
        total_size = sum(self._estimate_size(item) for item in items)
        target_size = int(total_size * target_ratio)

        # Sort by priority
        prioritized = sorted(
            items, key=lambda x: self._calculate_priority(x), reverse=True
        )

        # Select items to keep
        selected = []
        current_size = 0

        for item in prioritized:
            item_size = self._estimate_size(item)
            if current_size + item_size <= target_size:
                selected.append(self._compress_item(item))
                current_size += item_size

        return selected

    def _calculate_priority(self, item: Dict) -> int:
        """Calculate priority score"""
        base_priority = self.priorities.get(item.get("type", "general"), 30)

        # Adjustment factors
        if item.get("important"):
            base_priority += 30

        if item.get("recent"):
            base_priority += 20

        if item.get("success"):
            base_priority += 10

        return base_priority

    def _estimate_size(self, item: Dict) -> int:
        """Estimate item size"""
        text = json.dumps(item, ensure_ascii=False)
        return len(text) // 4  # Rough token count estimate

    def _compress_item(self, item: Dict) -> Dict:
        """Compress single item"""
        item_type = item.get("type", "general")

        # Keep decisions complete
        if item_type in ["decision", "constraint", "user_preference"]:
            return item

        # Compress other types
        compressed = {
            "type": item_type,
            "summary": self._summarize(item.get("content", "")),
        }

        # Preserve key fields
        for key in ["timestamp", "status", "file"]:
            if key in item:
                compressed[key] = item[key]

        return compressed

    def _summarize(self, text: str, max_length: int = 100) -> str:
        """Create summary"""
        if len(text) <= max_length:
            return text
        return text[:max_length] + "..."


# ==================== Retrieval Enhancer ====================


class RetrievalEnhancer:
    """Retrieval Enhancer - Retrieves relevant information from memory"""

    def __init__(self, memory_paths: Dict[str, Path] = None):
        self.memory_paths = memory_paths or {}
        self.index: Dict[str, List[Dict]] = {}

    def build_index(self):
        """Build retrieval index"""
        for level, path in self.memory_paths.items():
            if path and path.exists():
                content = path.read_text(encoding="utf-8")
                self.index[level] = self._parse_content(content)

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        """Retrieve relevant information"""
        results = []

        for level, entries in self.index.items():
            for entry in entries:
                score = self._calculate_relevance(query, entry.get("content", ""))
                if score > 0.3:
                    results.append(
                        {
                            "level": level,
                            "content": entry.get("content", "")[:200],
                            "score": score,
                        }
                    )

        results.sort(key=lambda x: -x["score"])
        return results[:top_k]

    def enhance_context(self, current_context: str, query: str) -> str:
        """Enhance current context"""
        relevant = self.retrieve(query)

        if not relevant:
            return current_context

        enhancement = "\n\n## Retrieval Augmented Context\n\n"
        for info in relevant:
            enhancement += f"**[{info['level']}]** {info['content']}\n\n"

        return enhancement + current_context

    def _parse_content(self, content: str) -> List[Dict]:
        """Parse content into entries"""
        paragraphs = content.split("\n\n")
        return [{"content": p.strip()} for p in paragraphs if p.strip()]

    def _calculate_relevance(self, query: str, content: str) -> float:
        """Calculate relevance score"""
        query_words = set(query.lower().split())
        content_words = set(content.lower().split())

        if not query_words or not content_words:
            return 0.0

        intersection = query_words & content_words
        union = query_words | content_words

        return len(intersection) / len(union) if union else 0.0


# ==================== Session Memory Manager ====================


class SessionMemory:
    """Session Memory Manager - Manages session-level memory"""

    def __init__(self):
        self.session_file = SESSION_MEMORY_FILE
        self.data = self._load()

    def add_entry(self, entry_type: str, content: str, metadata: Dict = None):
        """Add entry to session memory"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": entry_type,
            "content": content,
            "metadata": metadata or {},
        }

        self.data["entries"].append(entry)
        self._save()

    def get_entries(self, entry_type: str = None) -> List[Dict]:
        """Get entries from session memory"""
        if entry_type:
            return [e for e in self.data["entries"] if e["type"] == entry_type]
        return self.data["entries"]

    def get_summary(self) -> Dict:
        """Get session summary"""
        entries = self.data["entries"]

        by_type = {}
        for entry in entries:
            t = entry["type"]
            if t not in by_type:
                by_type[t] = 0
            by_type[t] += 1

        return {
            "total_entries": len(entries),
            "by_type": by_type,
            "start_time": self.data.get("start_time"),
            "last_update": self.data.get("last_update"),
        }

    def _load(self) -> Dict:
        """Load session data"""
        if self.session_file.exists():
            return json.loads(self.session_file.read_text(encoding="utf-8"))
        return {
            "start_time": datetime.now().isoformat(),
            "last_update": None,
            "entries": [],
        }

    def _save(self):
        """Save session data"""
        self.data["last_update"] = datetime.now().isoformat()
        self.session_file.parent.mkdir(parents=True, exist_ok=True)
        self.session_file.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def clear(self):
        """Clear session memory"""
        self.data = {
            "start_time": datetime.now().isoformat(),
            "last_update": None,
            "entries": [],
        }
        self._save()


# ==================== Main Commands ====================


def detect_decay(args):
    """Detect information decay"""
    detector = DecayDetector(decay_threshold=args.threshold)
    detector.print_decay_report(args.current_round)


def register_info(args):
    """Register critical information"""
    detector = DecayDetector()
    detector.register_info(
        info_id=args.id,
        info_type=args.type,
        content=args.content,
        position=args.position,
        current_round=args.current_round,
    )


def check_position(args):
    """Check information position"""
    detector = DecayDetector()
    warning = detector.check_position(args.id, args.position, args.total)

    if warning:
        print(warning)
    else:
        print(f"✅ Position safe: Information '{args.id}' is in safe zone")


def compress_context(args):
    """Compress context"""
    compressor = SmartCompressor()

    # Sample data
    sample_items = [
        {
            "type": "decision",
            "content": "Use Feishu as notification channel",
            "important": True,
        },
        {"type": "conversation", "content": "User asked about project progress..."},
        {"type": "code", "content": "function calculateSum(a, b) { return a + b; }"},
    ]

    compressed = compressor.compress(sample_items, target_ratio=args.ratio)

    print(f"\n{'=' * 60}")
    print(f"Smart Compression Results")
    print(f"{'=' * 60}")
    print(f"Original items: {len(sample_items)}")
    print(f"Compressed items: {len(compressed)}")
    print(f"Target ratio: {args.ratio}")
    print(f"\nCompressed content:")
    for item in compressed:
        print(
            f"  - [{item.get('type')}] {item.get('summary', item.get('content', ''))[:50]}"
        )
    print(f"{'=' * 60}\n")


def enhance_context(args):
    """Enhance context with retrieval"""
    # Use MEMORY.md as long-term memory
    memory_paths = {"long_term": Path("MEMORY.md")}

    enhancer = RetrievalEnhancer(memory_paths)
    enhancer.build_index()

    results = enhancer.retrieve(args.query, top_k=args.top_k)

    print(f"\n{'=' * 60}")
    print(f"Retrieval Augmentation Results")
    print(f"{'=' * 60}")
    print(f"Query: {args.query}")
    print(f"\nRelevant results ({len(results)} items):")

    for i, result in enumerate(results, 1):
        print(f"\n{i}. [{result['level']}] Relevance: {result['score']:.2f}")
        print(f"   {result['content'][:100]}...")

    print(f"\n{'=' * 60}\n")


def session_summary(args):
    """Show session summary"""
    memory = SessionMemory()
    summary = memory.get_summary()

    print(f"\n{'=' * 60}")
    print(f"Session Memory Summary")
    print(f"{'=' * 60}")
    print(f"Start time: {summary.get('start_time', 'N/A')}")
    print(f"Last update: {summary.get('last_update', 'N/A')}")
    print(f"Total entries: {summary.get('total_entries', 0)}")

    if summary.get("by_type"):
        print(f"\nBy type distribution:")
        for entry_type, count in summary["by_type"].items():
            print(f"  {entry_type}: {count}")

    print(f"{'=' * 60}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Smart Context Manager - Intelligent Context Management"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # detect-decay
    decay_parser = subparsers.add_parser(
        "detect-decay", help="Detect information decay"
    )
    decay_parser.add_argument(
        "--current-round", type=int, default=0, help="Current round number"
    )
    decay_parser.add_argument(
        "--threshold", type=int, default=20, help="Decay threshold"
    )

    # register
    reg_parser = subparsers.add_parser("register", help="Register critical information")
    reg_parser.add_argument("--id", required=True, help="Information ID")
    reg_parser.add_argument("--type", required=True, help="Information type")
    reg_parser.add_argument("--content", required=True, help="Information content")
    reg_parser.add_argument(
        "--position", type=int, default=0, help="Position in context"
    )
    reg_parser.add_argument(
        "--current-round", type=int, default=0, help="Current round number"
    )

    # check-position
    pos_parser = subparsers.add_parser(
        "check-position", help="Check information position"
    )
    pos_parser.add_argument("--id", required=True, help="Information ID")
    pos_parser.add_argument(
        "--position", type=int, required=True, help="Current position"
    )
    pos_parser.add_argument("--total", type=int, required=True, help="Total length")

    # compress
    comp_parser = subparsers.add_parser("compress", help="Smart compression")
    comp_parser.add_argument(
        "--ratio", type=float, default=0.3, help="Target compression ratio"
    )

    # enhance
    enh_parser = subparsers.add_parser("enhance", help="Retrieval augmentation")
    enh_parser.add_argument("--query", required=True, help="Query text")
    enh_parser.add_argument("--top-k", type=int, default=5, help="Number of results")

    # session-summary
    subparsers.add_parser("session-summary", help="Show session summary")

    args = parser.parse_args()

    if args.command == "detect-decay":
        detect_decay(args)
    elif args.command == "register":
        register_info(args)
    elif args.command == "check-position":
        check_position(args)
    elif args.command == "compress":
        compress_context(args)
    elif args.command == "enhance":
        enhance_context(args)
    elif args.command == "session-summary":
        session_summary(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
