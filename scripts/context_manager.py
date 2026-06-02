#!/usr/bin/env python3
"""
Smart Context Manager - 智能上下文管理

解决论文指出的上下文衰减问题，实现：
1. 衰减检测 - 检测信息是否正在衰减
2. 智能压缩 - 保留关键信息的压缩
3. 检索增强 - 从记忆中检索相关信息
4. 记忆同步 - 同步各层记忆

使用方式：
    python scripts/context_manager.py detect-decay --current-round 45
    python scripts/context_manager.py compress --target-ratio 0.3
    python scripts/context_manager.py enhance --query "用户偏好"
    python scripts/context_manager.py register --id "pref1" --type "user_preference" --content "使用飞书"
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

# 上下文管理目录
CONTEXT_DIR = Path(".dumate/context")
SESSION_MEMORY_FILE = CONTEXT_DIR / "session_memory.json"
INFO_REGISTRY_FILE = CONTEXT_DIR / "info_registry.json"
CONFIG_FILE = CONTEXT_DIR / "config.yaml"


# ==================== 衰减检测器 ====================

class Importance(Enum):
    """信息重要性"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class InformationRecord:
    """信息记录"""
    info_id: str
    info_type: str
    content: str
    position: int  # 在上下文中的位置
    registered_round: int
    last_referenced_round: int
    reference_count: int
    importance: Importance


class DecayDetector:
    """衰减检测器"""
    
    def __init__(self, decay_threshold: int = 20):
        self.decay_threshold = decay_threshold
        self.info_registry: Dict[str, InformationRecord] = {}
        self._load_registry()
    
    def register_info(self, info_id: str, info_type: str, content: str, 
                      position: int = 0, current_round: int = 0):
        """注册信息"""
        importance = self._calculate_importance(info_type, content)
        
        record = InformationRecord(
            info_id=info_id,
            info_type=info_type,
            content=content,
            position=position,
            registered_round=current_round,
            last_referenced_round=current_round,
            reference_count=0,
            importance=importance
        )
        
        self.info_registry[info_id] = record
        self._save_registry()
        
        print(f"已注册: {info_id} (类型: {info_type}, 重要性: {importance.value})")
    
    def record_reference(self, info_id: str, current_round: int):
        """记录引用"""
        if info_id in self.info_registry:
            self.info_registry[info_id].last_referenced_round = current_round
            self.info_registry[info_id].reference_count += 1
            self._save_registry()
    
    def detect_decayed(self, current_round: int) -> List[Dict]:
        """检测衰减的信息"""
        decayed = []
        
        for info_id, record in self.info_registry.items():
            rounds_since_ref = current_round - record.last_referenced_round
            
            # 确定衰减阈值
            threshold = self.decay_threshold
            if record.importance == Importance.HIGH:
                threshold = self.decay_threshold // 2
            elif record.importance == Importance.MEDIUM:
                threshold = int(self.decay_threshold * 0.75)
            
            is_decayed = rounds_since_ref >= threshold
            
            if is_decayed:
                decayed.append({
                    "id": info_id,
                    "type": record.info_type,
                    "content": record.content[:100] + "..." if len(record.content) > 100 else record.content,
                    "importance": record.importance.value,
                    "rounds_since_reference": rounds_since_ref,
                    "threshold": threshold,
                    "recommendation": self._get_recommendation(record, rounds_since_ref)
                })
        
        return decayed
    
    def check_position(self, info_id: str, current_position: int, total_length: int) -> Optional[str]:
        """检查位置是否在危险区"""
        # 中间 40% 区域是危险区
        danger_start = int(total_length * 0.3)
        danger_end = int(total_length * 0.7)
        
        if danger_start &lt;= current_position &lt;= danger_end:
            return (
                f"⚠️ 位置警告: 信息 '{info_id}' 位于上下文中间区域 "
                f"({current_position}/{total_length})，可能被忽略。\n"
                f"   建议: 移至开头或结尾以提高注意力。"
            )
        return None
    
    def get_refresh_list(self, current_round: int) -> List[str]:
        """获取需要刷新的信息列表"""
        decayed = self.detect_decayed(current_round)
        return [item["id"] for item in decayed if item["importance"] == "high"]
    
    def _calculate_importance(self, info_type: str, content: str) -> Importance:
        """计算重要性"""
        high_types = ["user_preference", "constraint", "goal", "critical_info", "decision"]
        medium_types = ["state", "progress", "config"]
        
        if info_type in high_types:
            return Importance.HIGH
        elif info_type in medium_types:
            return Importance.MEDIUM
        else:
            return Importance.LOW
    
    def _get_recommendation(self, record: InformationRecord, rounds_since: int) -> str:
        """获取建议"""
        if record.importance == Importance.HIGH:
            return "🔴 立即重申: 高重要性信息正在衰减"
        elif record.importance == Importance.MEDIUM:
            return "🟡 考虑重申: 中等重要性信息已衰减"
        else:
            return "🟢 可以忽略: 低重要性信息"
    
    def _load_registry(self):
        """加载注册表"""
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
                    importance=Importance(item.get("importance", "low"))
                )
    
    def _save_registry(self):
        """保存注册表"""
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
                    "importance": r.importance.value
                }
                for r in self.info_registry.values()
            ]
        }
        
        INFO_REGISTRY_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
    
    def print_decay_report(self, current_round: int):
        """打印衰减报告"""
        decayed = self.detect_decayed(current_round)
        
        print(f"\n{'='*60}")
        print(f"衰减检测报告")
        print(f"{'='*60}")
        print(f"当前轮数: {current_round}")
        print(f"注册信息数: {len(self.info_registry)}")
        print(f"衰减信息数: {len(decayed)}")
        
        if decayed:
            print(f"\n衰减的信息:")
            for item in decayed:
                print(f"\n  [{item['importance'].upper()}] {item['id']}")
                print(f"    类型: {item['type']}")
                print(f"    内容: {item['content']}")
                print(f"    最后引用: {item['rounds_since_reference']} 轮前 (阈值: {item['threshold']})")
                print(f"    建议: {item['recommendation']}")
        else:
            print(f"\n✅ 无衰减信息")
        
        print(f"{'='*60}\n")


# ==================== 智能压缩器 ====================

class SmartCompressor:
    """智能压缩器"""
    
    def __init__(self):
        self.priorities = {
            "decision": 100,
            "constraint": 95,
            "user_preference": 90,
            "error": 85,
            "code": 70,
            "conversation": 50,
            "general": 30
        }
    
    def compress(self, items: List[Dict], target_ratio: float = 0.3) -&gt; List[Dict]:
        """
        智能压缩
        
        Args:
            items: 待压缩的项目列表
            target_ratio: 目标压缩比例
        
        Returns:
            压缩后的项目列表
        """
        if not items:
            return []
        
        # 计算目标大小
        total_size = sum(self._estimate_size(item) for item in items)
        target_size = int(total_size * target_ratio)
        
        # 排序
        prioritized = sorted(
            items,
            key=lambda x: self._calculate_priority(x),
            reverse=True
        )
        
        # 选择保留项
        selected = []
        current_size = 0
        
        for item in prioritized:
            item_size = self._estimate_size(item)
            if current_size + item_size &lt;= target_size:
                selected.append(self._compress_item(item))
                current_size += item_size
        
        return selected
    
    def _calculate_priority(self, item: Dict) -&gt; int:
        """计算优先级"""
        base_priority = self.priorities.get(item.get("type", "general"), 30)
        
        # 调整因素
        if item.get("important"):
            base_priority += 30
        
        if item.get("recent"):
            base_priority += 20
        
        if item.get("success"):
            base_priority += 10
        
        return base_priority
    
    def _estimate_size(self, item: Dict) -&gt; int:
        """估算大小"""
        text = json.dumps(item, ensure_ascii=False)
        return len(text) // 4  # 粗略估算 token 数
    
    def _compress_item(self, item: Dict) -&gt; Dict:
        """压缩单个项目"""
        item_type = item.get("type", "general")
        
        # 决策类完整保留
        if item_type in ["decision", "constraint", "user_preference"]:
            return item
        
        # 其他类型压缩内容
        compressed = {
            "type": item_type,
            "summary": self._summarize(item.get("content", ""))
        }
        
        # 保留关键字段
        for key in ["timestamp", "status", "file"]:
            if key in item:
                compressed[key] = item[key]
        
        return compressed
    
    def _summarize(self, text: str, max_length: int = 100) -&gt; str:
        """摘要"""
        if len(text) &lt;= max_length:
            return text
        return text[:max_length] + "..."


# ==================== 检索增强器 ====================

class RetrievalEnhancer:
    """检索增强器"""
    
    def __init__(self, memory_paths: Dict[str, Path] = None):
        self.memory_paths = memory_paths or {}
        self.index: Dict[str, List[Dict]] = {}
    
    def build_index(self):
        """构建索引"""
        for level, path in self.memory_paths.items():
            if path and path.exists():
                content = path.read_text(encoding="utf-8")
                self.index[level] = self._parse_content(content)
    
    def retrieve(self, query: str, top_k: int = 5) -&gt; List[Dict]:
        """检索相关信息"""
        results = []
        
        for level, entries in self.index.items():
            for entry in entries:
                score = self._calculate_relevance(query, entry.get("content", ""))
                if score &gt; 0.3:
                    results.append({
                        "level": level,
                        "content": entry.get("content", "")[:200],
                        "score": score
                    })
        
        results.sort(key=lambda x: -x["score"])
        return results[:top_k]
    
    def enhance_context(self, current_context: str, query: str) -&gt; str:
        """增强上下文"""
        relevant = self.retrieve(query)
        
        if not relevant:
            return current_context
        
        enhancement = "\n\n## 检索增强信息\n\n"
        for info in relevant:
            enhancement += f"**[{info['level']}]** {info['content']}\n\n"
        
        return enhancement + current_context
    
    def _parse_content(self, content: str) -&gt; List[Dict]:
        """解析内容"""
        paragraphs = content.split("\n\n")
        return [{"content": p.strip()} for p in paragraphs if p.strip()]
    
    def _calculate_relevance(self, query: str, content: str) -&gt; float:
        """计算相关性"""
        query_words = set(query.lower().split())
        content_words = set(content.lower().split())
        
        if not query_words or not content_words:
            return 0.0
        
        intersection = query_words &amp; content_words
        union = query_words | content_words
        
        return len(intersection) / len(union) if union else 0.0


# ==================== 会话记忆管理 ====================

class SessionMemory:
    """会话记忆管理"""
    
    def __init__(self):
        self.session_file = SESSION_MEMORY_FILE
        self.data = self._load()
    
    def add_entry(self, entry_type: str, content: str, metadata: Dict = None):
        """添加条目"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": entry_type,
            "content": content,
            "metadata": metadata or {}
        }
        
        self.data["entries"].append(entry)
        self._save()
    
    def get_entries(self, entry_type: str = None) -&gt; List[Dict]:
        """获取条目"""
        if entry_type:
            return [e for e in self.data["entries"] if e["type"] == entry_type]
        return self.data["entries"]
    
    def get_summary(self) -&gt; Dict:
        """获取摘要"""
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
            "last_update": self.data.get("last_update")
        }
    
    def _load(self) -&gt; Dict:
        """加载"""
        if self.session_file.exists():
            return json.loads(self.session_file.read_text(encoding="utf-8"))
        return {
            "start_time": datetime.now().isoformat(),
            "last_update": None,
            "entries": []
        }
    
    def _save(self):
        """保存"""
        self.data["last_update"] = datetime.now().isoformat()
        self.session_file.parent.mkdir(parents=True, exist_ok=True)
        self.session_file.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
    
    def clear(self):
        """清空"""
        self.data = {
            "start_time": datetime.now().isoformat(),
            "last_update": None,
            "entries": []
        }
        self._save()


# ==================== 主命令 ====================

def detect_decay(args):
    """检测衰减"""
    detector = DecayDetector(decay_threshold=args.threshold)
    detector.print_decay_report(args.current_round)


def register_info(args):
    """注册信息"""
    detector = DecayDetector()
    detector.register_info(
        info_id=args.id,
        info_type=args.type,
        content=args.content,
        position=args.position,
        current_round=args.current_round
    )


def check_position(args):
    """检查位置"""
    detector = DecayDetector()
    warning = detector.check_position(args.id, args.position, args.total)
    
    if warning:
        print(warning)
    else:
        print(f"✅ 位置安全: 信息 '{args.id}' 位于安全区域")


def compress_context(args):
    """压缩上下文"""
    compressor = SmartCompressor()
    
    # 示例数据
    sample_items = [
        {"type": "decision", "content": "使用飞书作为通知渠道", "important": True},
        {"type": "conversation", "content": "用户询问关于项目的进度..."},
        {"type": "code", "content": "function calculateSum(a, b) { return a + b; }"}
    ]
    
    compressed = compressor.compress(sample_items, target_ratio=args.ratio)
    
    print(f"\n{'='*60}")
    print(f"智能压缩结果")
    print(f"{'='*60}")
    print(f"原始项目数: {len(sample_items)}")
    print(f"压缩后项目数: {len(compressed)}")
    print(f"目标比例: {args.ratio}")
    print(f"\n压缩后内容:")
    for item in compressed:
        print(f"  - [{item.get('type')}] {item.get('summary', item.get('content', ''))[:50]}")
    print(f"{'='*60}\n")


def enhance_context(args):
    """增强上下文"""
    # 使用 MEMORY.md 作为长期记忆
    memory_paths = {
        "long_term": Path("C:/Users/xiongshi/AppData/Roaming/qianfan-desktop-app/qianfan_desk_xdg/774e43fbcd1849da88dfd8a2d6ee24c8/config/opencode/MEMORY.md")
    }
    
    enhancer = RetrievalEnhancer(memory_paths)
    enhancer.build_index()
    
    results = enhancer.retrieve(args.query, top_k=args.top_k)
    
    print(f"\n{'='*60}")
    print(f"检索增强结果")
    print(f"{'='*60}")
    print(f"查询: {args.query}")
    print(f"\n相关结果 ({len(results)} 条):")
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. [{result['level']}] 相关性: {result['score']:.2f}")
        print(f"   {result['content'][:100]}...")
    
    print(f"\n{'='*60}\n")


def session_summary(args):
    """会话摘要"""
    memory = SessionMemory()
    summary = memory.get_summary()
    
    print(f"\n{'='*60}")
    print(f"会话记忆摘要")
    print(f"{'='*60}")
    print(f"开始时间: {summary.get('start_time', 'N/A')}")
    print(f"最后更新: {summary.get('last_update', 'N/A')}")
    print(f"总条目数: {summary.get('total_entries', 0)}")
    
    if summary.get("by_type"):
        print(f"\n按类型分布:")
        for entry_type, count in summary["by_type"].items():
            print(f"  {entry_type}: {count}")
    
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Smart Context Manager - 智能上下文管理"
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # detect-decay
    decay_parser = subparsers.add_parser("detect-decay", help="检测信息衰减")
    decay_parser.add_argument("--current-round", type=int, default=0, help="当前轮数")
    decay_parser.add_argument("--threshold", type=int, default=20, help="衰减阈值")
    
    # register
    reg_parser = subparsers.add_parser("register", help="注册关键信息")
    reg_parser.add_argument("--id", required=True, help="信息ID")
    reg_parser.add_argument("--type", required=True, help="信息类型")
    reg_parser.add_argument("--content", required=True, help="信息内容")
    reg_parser.add_argument("--position", type=int, default=0, help="位置")
    reg_parser.add_argument("--current-round", type=int, default=0, help="当前轮数")
    
    # check-position
    pos_parser = subparsers.add_parser("check-position", help="检查信息位置")
    pos_parser.add_argument("--id", required=True, help="信息ID")
    pos_parser.add_argument("--position", type=int, required=True, help="当前位置")
    pos_parser.add_argument("--total", type=int, required=True, help="总长度")
    
    # compress
    comp_parser = subparsers.add_parser("compress", help="智能压缩")
    comp_parser.add_argument("--ratio", type=float, default=0.3, help="目标压缩比例")
    
    # enhance
    enh_parser = subparsers.add_parser("enhance", help="检索增强")
    enh_parser.add_argument("--query", required=True, help="查询文本")
    enh_parser.add_argument("--top-k", type=int, default=5, help="返回数量")
    
    # session-summary
    subparsers.add_parser("session-summary", help="会话摘要")
    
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
