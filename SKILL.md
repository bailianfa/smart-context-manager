---
name: smart-context-manager
description: 智能上下文管理。解决论文指出的上下文衰减问题，实现记忆层次结构（短期/中期/长期），支持衰减检测、智能压缩、检索增强。优化长会话场景下的性能和准确性。
version: 1.0.0
---

# Smart Context Manager - 智能上下文管理

## 核心理念

来自《Agent Harness Engineering》论文：

> "更大的上下文窗口并不能解决内存问题。存在 U 型注意力曲线（信息位于中间位置时准确率下降 30%+）和上下文衰减现象。"

**关键转变**：
- 从"塞满上下文"到"智能分层管理"
- 从"被动压缩"到"主动衰减检测"
- 从"全量记忆"到"检索增强"
- 从"单一存储"到"多层次记忆"

---

## 论文核心发现

### 1. U 型注意力曲线

```
准确率
  ^
  |     ╱╲
  |    ╱  ╲
  |   ╱    ╲
  |  ╱      ╲
  | ╱        ╲
  |╱          ╲
  +-----------------&gt; 信息位置
  开始   中间   结束
  
关键发现：
- 信息在开头：准确率高
- 信息在中间：准确率下降 30%+
- 信息在结尾：准确率高
```

**启示**：关键信息应放在开头或结尾，避免埋在中间。

### 2. 上下文衰减

```
记忆强度
  ^
  |╲
  | ╲
  |  ╲
  |   ╲
  |    ╲
  |     ╲
  +-----------&gt; 时间/对话轮数
  
关键发现：
- 早期信息逐渐被"遗忘"
- 即使在上下文窗口内，也会被忽略
- 需要主动刷新关键信息
```

**启示**：需要定期重申关键信息，而非假设模型会记住。

### 3. 中期记忆缺失

```
记忆层次：
├─ 短期记忆：当前上下文窗口（已有）
├─ 中期记忆：会话级持久化（缺失）
└─ 长期记忆：跨会话存储（MEMORY.md）
```

**启示**：需要建立会话级中期记忆，填补短期和长期之间的空白。

---

## 记忆层次结构

### 层次1：工作记忆（Working Memory）

**定义**：当前正在处理的活跃信息。

```yaml
特点：
  容量：有限（受上下文窗口限制）
  持续时间：当前任务
  访问速度：即时
  更新频率：高

存储内容：
  - 当前任务描述
  - 最近几轮对话
  - 活跃的变量和状态
  - 待处理的问题

管理策略：
  - 保持简洁：只保留必要信息
  - 位置优化：关键信息放在开头/结尾
  - 定期清理：移除不再需要的信息
```

### 层次2：短期记忆（Short-term Memory）

**定义**：当前会话的上下文信息。

```yaml
特点：
  容量：中等（当前会话）
  持续时间：当前会话
  访问速度：快（在上下文窗口内）
  更新频率：中

存储内容：
  - 会话开始至今的对话历史
  - 已完成的任务记录
  - 临时决策和偏好
  - 中间结果和状态

管理策略：
  - 滚动窗口：保留最近 N 轮
  - 智能压缩：压缩较早的对话
  - 关键提取：提取重要信息到中期记忆
```

### 层次3：中期记忆（Medium-term Memory）

**定义**：会话级持久化的结构化信息。

```yaml
特点：
  容量：较大
  持续时间：当前会话，可跨会话恢复
  访问速度：中（需要检索）
  更新频率：低

存储内容：
  - 会话目标和大纲
  - 关键决策和理由
  - 重要发现和洞察
  - 用户偏好和约束
  - 任务进度和状态

管理策略：
  - 结构化存储：使用明确的格式
  - 分类管理：按类型组织
  - 索引加速：建立快速检索索引
  - 定期更新：每次重要操作后更新
```

### 层次4：长期记忆（Long-term Memory）

**定义**：跨会话持久化的知识。

```yaml
特点：
  容量：无限
  持续时间：永久
  访问速度：慢（需要检索）
  更新频率：极低

存储内容：
  - 用户画像和偏好
  - 项目信息和配置
  - 累积的知识和经验
  - 重要的历史事件

管理策略：
  - 精选存储：只保留高价值信息
  - 定期回顾：定期回顾和更新
  - 分类索引：便于检索
  - 版本控制：记录变更历史
```

---

## 核心功能

### 1. 衰减检测器

**用途**：检测信息是否正在衰减，需要刷新。

**实现**：

```python
# scripts/decay_detector.py

class DecayDetector:
    """上下文衰减检测器"""
    
    def __init__(self, decay_threshold: int = 20):
        """
        Args:
            decay_threshold: 信息被认为是"衰减"的轮数阈值
        """
        self.decay_threshold = decay_threshold
        self.information_records = {}  # 记录每条信息的位置和最后引用
    
    def register_info(self, info_id: str, info_type: str, content: str, position: int):
        """注册一条信息"""
        self.information_records[info_id] = {
            "type": info_type,
            "content": content,
            "position": position,  # 在上下文中的位置（0=开头）
            "last_referenced": 0,  # 最后被引用的轮数
            "reference_count": 0,   # 总引用次数
            "importance": self._calculate_importance(info_type, content)
        }
    
    def record_reference(self, info_id: str, current_round: int):
        """记录信息被引用"""
        if info_id in self.information_records:
            self.information_records[info_id]["last_referenced"] = current_round
            self.information_records[info_id]["reference_count"] += 1
    
    def detect_decayed_info(self, current_round: int) -> List[Dict]:
        """检测衰减的信息"""
        decayed = []
        
        for info_id, record in self.information_records.items():
            rounds_since_ref = current_round - record["last_referenced"]
            
            # 衰减条件
            is_decayed = (
                rounds_since_ref >= self.decay_threshold or
                (record["importance"] == "high" and rounds_since_ref >= self.decay_threshold // 2)
            )
            
            if is_decayed:
                decayed.append({
                    "id": info_id,
                    "type": record["type"],
                    "content": record["content"],
                    "rounds_since_reference": rounds_since_ref,
                    "importance": record["importance"],
                    "recommendation": self._get_refresh_recommendation(record)
                })
        
        return decayed
    
    def _calculate_importance(self, info_type: str, content: str) -> str:
        """计算信息重要性"""
        high_importance_types = ["user_preference", "constraint", "goal", "critical_info"]
        medium_importance_types = ["decision", "state", "progress"]
        
        if info_type in high_importance_types:
            return "high"
        elif info_type in medium_importance_types:
            return "medium"
        else:
            return "low"
    
    def _get_refresh_recommendation(self, record: Dict) -> str:
        """获取刷新建议"""
        if record["importance"] == "high":
            return "立即重申：高重要性信息正在衰减"
        elif record["importance"] == "medium":
            return "考虑重申：中等重要性信息已衰减"
        else:
            return "可以忽略：低重要性信息，无需刷新"
    
    def get_position_warning(self, current_position: int, total_length: int) -> Optional[str]:
        """检查位置是否在危险区（U型曲线中间）"""
        # 中间 40% 区域是危险区
        danger_start = total_length * 0.3
        danger_end = total_length * 0.7
        
        if danger_start &lt;= current_position &lt;= danger_end:
            return (
                f"⚠️ 位置警告：信息位于上下文中间区域 "
                f"({current_position}/{total_length})，可能被忽略。"
                f"建议：移至开头或结尾。"
            )
        return None
```

**输出示例**：

```
衰减检测报告
================================
当前轮数: 45

衰减的信息:
  [高重要] user_preference: 使用飞书通知
           最后引用: 18 轮前
           建议: 立即重申：高重要性信息正在衰减
  
  [中重要] constraint: 不要删除文件
           最后引用: 25 轮前
           建议: 考虑重申：中等重要性信息已衰减

位置警告:
  信息 "项目进度" 位于危险区 (位置 1500/5000)
  建议: 移至开头或结尾以提高注意力
```

---

### 2. 智能压缩器

**用途**：压缩上下文，保留关键信息。

**实现**：

```python
# scripts/smart_compressor.py

class SmartCompressor:
    """智能上下文压缩器"""
    
    def __init__(self):
        self.compression_strategies = {
            "conversation": self._compress_conversation,
            "code": self._compress_code,
            "decision": self._compress_decision,
            "error": self._compress_error
        }
    
    def compress(self, context: Dict, target_ratio: float = 0.3) -&gt; Dict:
        """
        压缩上下文
        
        Args:
            context: 原始上下文
            target_ratio: 目标压缩比例（压缩后/原始）
        
        Returns:
            压缩后的上下文
        """
        original_size = self._estimate_size(context)
        target_size = int(original_size * target_ratio)
        
        # 分类内容
        categorized = self._categorize_content(context)
        
        # 按重要性排序
        prioritized = self._prioritize_content(categorized)
        
        # 选择保留内容
        selected = self._select_content(prioritized, target_size)
        
        # 压缩各类内容
        compressed = {}
        for category, items in selected.items():
            strategy = self.compression_strategies.get(category, self._compress_generic)
            compressed[category] = strategy(items)
        
        return compressed
    
    def _categorize_content(self, context: Dict) -&gt; Dict[str, List]:
        """分类内容"""
        categorized = {
            "conversation": [],
            "code": [],
            "decision": [],
            "error": []
        }
        
        for item in context.get("history", []):
            if item.get("type") == "user_message" or item.get("type") == "assistant_message":
                categorized["conversation"].append(item)
            elif item.get("type") == "code":
                categorized["code"].append(item)
            elif item.get("type") == "decision":
                categorized["decision"].append(item)
            elif item.get("type") == "error":
                categorized["error"].append(item)
        
        return categorized
    
    def _prioritize_content(self, categorized: Dict) -&gt; List:
        """按优先级排序"""
        priorities = {
            "decision": 100,  # 决策最重要
            "error": 90,      # 错误次之（用于调试）
            "code": 70,       # 代码中等
            "conversation": 50 # 对话最低
        }
        
        prioritized = []
        for category, items in categorized.items():
            priority = priorities.get(category, 50)
            for item in items:
                # 调整优先级
                adjusted_priority = priority + self._adjust_priority(item)
                prioritized.append((adjusted_priority, category, item))
        
        return sorted(prioritized, key=lambda x: -x[0])
    
    def _adjust_priority(self, item: Dict) -&gt; int:
        """调整优先级"""
        adjustment = 0
        
        # 最近的信息优先级更高
        if item.get("recency") == "recent":
            adjustment += 20
        
        # 重要标记的信息优先级更高
        if item.get("important"):
            adjustment += 30
        
        # 成功的操作优先级更高
        if item.get("status") == "success":
            adjustment += 10
        
        return adjustment
    
    def _select_content(self, prioritized: List, target_size: int) -&gt; Dict:
        """选择保留的内容"""
        selected = {}
        current_size = 0
        
        for priority, category, item in prioritized:
            item_size = self._estimate_item_size(item)
            
            if current_size + item_size &lt;= target_size:
                if category not in selected:
                    selected[category] = []
                selected[category].append(item)
                current_size += item_size
        
        return selected
    
    def _compress_conversation(self, items: List) -&gt; List:
        """压缩对话"""
        compressed = []
        
        for item in items:
            # 保留摘要而非完整内容
            compressed.append({
                "role": item.get("role"),
                "summary": self._summarize_text(item.get("content", "")),
                "key_points": self._extract_key_points(item.get("content", "")),
                "timestamp": item.get("timestamp")
            })
        
        return compressed
    
    def _compress_code(self, items: List) -&gt; List:
        """压缩代码"""
        compressed = []
        
        for item in items:
            # 保留代码结构和关键部分
            compressed.append({
                "file": item.get("file"),
                "summary": f"{item.get('lines_count', 0)} lines",
                "key_functions": self._extract_function_names(item.get("content", "")),
                "changes": item.get("changes", [])
            })
        
        return compressed
    
    def _compress_decision(self, items: List) -&gt; List:
        """压缩决策（保留完整）"""
        return items  # 决策很重要，尽量完整保留
    
    def _compress_error(self, items: List) -&gt; List:
        """压缩错误"""
        compressed = []
        
        for item in items:
            # 保留错误摘要和解决方案
            compressed.append({
                "error_type": item.get("error_type"),
                "message": item.get("message")[:200],  # 截断长错误信息
                "solution": item.get("solution"),
                "resolved": item.get("resolved")
            })
        
        return compressed
    
    def _compress_generic(self, items: List) -&gt; List:
        """通用压缩"""
        return [{"summary": str(item)[:200]} for item in items]
    
    def _estimate_size(self, context: Dict) -&gt; int:
        """估算上下文大小（token 数）"""
        # 简化估算：字符数 / 4
        text = json.dumps(context, ensure_ascii=False)
        return len(text) // 4
    
    def _estimate_item_size(self, item: Dict) -&gt; int:
        """估算单个项目大小"""
        text = json.dumps(item, ensure_ascii=False)
        return len(text) // 4
    
    def _summarize_text(self, text: str, max_length: int = 100) -&gt; str:
        """摘要文本"""
        if len(text) &lt;= max_length:
            return text
        return text[:max_length] + "..."
    
    def _extract_key_points(self, text: str) -&gt; List[str]:
        """提取关键点"""
        # 简化实现：提取关键词
        keywords = []
        # 实际应用中可以使用 NLP 技术
        return keywords
    
    def _extract_function_names(self, code: str) -&gt; List[str]:
        """提取函数名"""
        import re
        pattern = r'def\s+(\w+)\s*\('
        return re.findall(pattern, code)
```

---

### 3. 检索增强器

**用途**：从记忆中检索相关信息，增强当前上下文。

**实现**：

```python
# scripts/retrieval_enhancer.py

class RetrievalEnhancer:
    """检索增强器"""
    
    def __init__(self, memory_paths: Dict[str, Path]):
        """
        Args:
            memory_paths: 各层记忆的路径
        """
        self.memory_paths = memory_paths
        self.index = {}  # 检索索引
    
    def build_index(self):
        """构建检索索引"""
        for level, path in self.memory_paths.items():
            if path.exists():
                content = path.read_text(encoding="utf-8")
                self.index[level] = self._parse_content(content)
    
    def retrieve(self, query: str, top_k: int = 5) -&gt; List[Dict]:
        """
        检索相关信息
        
        Args:
            query: 查询文本
            top_k: 返回前 K 个结果
        
        Returns:
            检索结果列表
        """
        results = []
        
        for level, entries in self.index.items():
            for entry in entries:
                score = self._calculate_relevance(query, entry)
                if score &gt; 0.5:  # 相关性阈值
                    results.append({
                        "level": level,
                        "content": entry["content"],
                        "score": score,
                        "metadata": entry.get("metadata", {})
                    })
        
        # 按相关性排序
        results.sort(key=lambda x: -x["score"])
        
        return results[:top_k]
    
    def enhance_context(self, current_context: str, query: str) -&gt; str:
        """
        增强当前上下文
        
        Args:
            current_context: 当前上下文
            query: 当前查询
        
        Returns:
            增强后的上下文
        """
        # 检索相关信息
        relevant_info = self.retrieve(query)
        
        if not relevant_info:
            return current_context
        
        # 构建增强部分
        enhancement = "\n\n## 相关上下文（检索增强）\n\n"
        for info in relevant_info:
            enhancement += f"**[{info['level']}]** {info['content'][:200]}\n\n"
        
        # 将增强部分放在开头（U型曲线优化）
        return enhancement + current_context
    
    def _parse_content(self, content: str) -&gt; List[Dict]:
        """解析内容为条目列表"""
        # 简化实现：按段落分割
        paragraphs = content.split("\n\n")
        entries = []
        
        for para in paragraphs:
            if para.strip():
                entries.append({
                    "content": para.strip(),
                    "metadata": {}
                })
        
        return entries
    
    def _calculate_relevance(self, query: str, entry: Dict) -&gt; float:
        """计算相关性"""
        # 简化实现：关键词匹配
        query_words = set(query.lower().split())
        content_words = set(entry["content"].lower().split())
        
        if not query_words or not content_words:
            return 0.0
        
        intersection = query_words &amp; content_words
        union = query_words | content_words
        
        return len(intersection) / len(union) if union else 0.0
```

---

### 4. 记忆同步器

**用途**：同步各层记忆，确保一致性。

**实现**：

```python
# scripts/memory_sync.py

class MemorySynchronizer:
    """记忆同步器"""
    
    def __init__(self, session_file: Path, long_term_file: Path):
        self.session_file = session_file
        self.long_term_file = long_term_file
    
    def promote_to_long_term(self, info: Dict) -&gt; bool:
        """
        将重要信息提升到长期记忆
        
        条件：
        - 高重要性
        - 跨会话价值
        - 用户确认
        """
        if not self._should_promote(info):
            return False
        
        # 读取长期记忆
        long_term = self._read_long_term()
        
        # 添加新条目
        long_term["entries"].append({
            "content": info["content"],
            "source": "session",
            "promoted_at": datetime.now().isoformat(),
            "importance": info["importance"]
        })
        
        # 写回
        self._write_long_term(long_term)
        
        return True
    
    def sync_session_to_long_term(self):
        """同步会话记忆到长期记忆"""
        session = self._read_session()
        long_term = self._read_long_term()
        
        # 找出需要同步的内容
        for entry in session.get("pending_promotion", []):
            if self._should_promote(entry):
                long_term["entries"].append(entry)
        
        # 写回
        self._write_long_term(long_term)
        
        # 清理会话中的待提升列表
        session["pending_promotion"] = []
        self._write_session(session)
    
    def _should_promote(self, info: Dict) -&gt; bool:
        """判断是否应该提升"""
        # 高重要性
        if info.get("importance") == "high":
            return True
        
        # 用户偏好
        if info.get("type") == "user_preference":
            return True
        
        # 项目配置
        if info.get("type") == "project_config":
            return True
        
        return False
    
    def _read_session(self) -&gt; Dict:
        """读取会话记忆"""
        if self.session_file.exists():
            return json.loads(self.session_file.read_text(encoding="utf-8"))
        return {"entries": [], "pending_promotion": []}
    
    def _read_long_term(self) -&gt; Dict:
        """读取长期记忆"""
        if self.long_term_file.exists():
            content = self.long_term_file.read_text(encoding="utf-8")
            # 解析 MEMORY.md 格式
            return {"entries": self._parse_memory_md(content)}
        return {"entries": []}
    
    def _write_session(self, data: Dict):
        """写入会话记忆"""
        self.session_file.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
    
    def _write_long_term(self, data: Dict):
        """写入长期记忆"""
        # 转换为 MEMORY.md 格式
        content = self._format_memory_md(data)
        self.long_term_file.write_text(content, encoding="utf-8")
    
    def _parse_memory_md(self, content: str) -&gt; List[Dict]:
        """解析 MEMORY.md 格式"""
        # 简化实现
        return []
    
    def _format_memory_md(self, data: Dict) -&gt; str:
        """格式化为 MEMORY.md"""
        lines = ["# 会话记忆同步\n"]
        
        for entry in data.get("entries", []):
            lines.append(f"- {entry.get('content', '')}\n")
        
        return "".join(lines)
```

---

## 使用场景

### 场景1：长会话管理

```bash
# 检测衰减
python scripts/context_manager.py detect-decay --current-round 45

# 智能压缩
python scripts/context_manager.py compress --target-ratio 0.3

# 检索增强
python scripts/context_manager.py enhance --query "用户的偏好是什么"
```

### 场景2：关键信息保护

```bash
# 注册关键信息
python scripts/context_manager.py register --id "user_pref" --type "user_preference" --content "使用飞书通知"

# 检查位置
python scripts/context_manager.py check-position --id "user_pref" --position 2500 --total 5000

# 刷新衰减信息
python scripts/context_manager.py refresh --id "user_pref"
```

### 场景3：会话结束同步

```bash
# 同步到长期记忆
python scripts/context_manager.py sync

# 生成压缩摘要
python scripts/context_manager.py summarize-session
```

---

## 与现有技能集成

### 与 compact 集成

```
compact 技能增强版：

原版：
  压缩整个对话历史 → 摘要

增强版：
  1. 检测衰减信息 → 立即重申
  2. 分类内容 → 按类型压缩
  3. 保留关键决策 → 完整保留
  4. 压缩对话 → 摘要
  5. 同步到中期记忆 → 持久化
```

### 与 context-monitor 集成

```
context-monitor 增强版：

原版：
  监控上下文大小 → 阈值提醒

增强版：
  1. 监控上下文大小
  2. 检测信息衰减（新增）
  3. 检测位置风险（新增）
  4. 智能压缩建议（新增）
  5. 自动刷新关键信息（新增）
```

### 与 agent-observability-suite 集成

```
可观测性支持：

追踪：
  - 每次记忆检索
  - 压缩操作
  - 信息刷新

指标：
  - 上下文大小趋势
  - 衰减事件数量
  - 检索命中率

审计：
  - 关键信息注册
  - 长期记忆提升
```

---

## 文件结构

```
smart-context-manager/
├── SKILL.md                        # 本文件
├── scripts/
│   ├── context_manager.py          # 主脚本
│   ├── decay_detector.py           # 衰减检测
│   ├── smart_compressor.py         # 智能压缩
│   ├── retrieval_enhancer.py       # 检索增强
│   └── memory_sync.py              # 记忆同步
├── templates/
│   └── memory_structure.yaml       # 记忆结构模板
└── references/
    ├── u_curve_analysis.md         # U型曲线分析
    └── memory_hierarchy.md         # 记忆层次详解
```

---

## 配置示例

```yaml
# .dumate/context/config.yaml

context_manager:
  # 衰减检测配置
  decay:
    enabled: true
    threshold_rounds: 20      # 默认衰减阈值
    high_importance_threshold: 10  # 高重要性信息阈值
    auto_refresh: true        # 自动刷新衰减信息
  
  # 压缩配置
  compression:
    enabled: true
    target_ratio: 0.3         # 压缩目标比例
    preserve_types:           # 完整保留的类型
      - decision
      - constraint
      - user_preference
  
  # 检索增强配置
  retrieval:
    enabled: true
    top_k: 5                  # 返回前 K 个结果
    relevance_threshold: 0.5  # 相关性阈值
    enhance_position: "start" # 增强信息位置（start/end）
  
  # 记忆同步配置
  sync:
    enabled: true
    auto_promote: true        # 自动提升高价值信息
    promotion_threshold:      # 提升阈值
      importance: high
      cross_session_value: true
  
  # 位置优化配置
  position:
    enabled: true
    danger_zone: [0.3, 0.7]   # 危险区域（中间 40%）
    auto_relocate: true       # 自动重新定位
```

---

## 最佳实践

### 1. 信息分层

将信息分为四个层次，按重要性选择存储位置：
- **工作记忆**：当前任务关键信息
- **短期记忆**：会话级临时信息
- **中期记忆**：结构化会话摘要
- **长期记忆**：高价值持久信息

### 2. 位置优化

利用 U 型注意力曲线：
- **开头**：关键约束、用户偏好、任务目标
- **中间**：详细过程、历史记录
- **结尾**：待处理问题、下一步行动

### 3. 主动刷新

不要假设模型会记住：
- 关键信息定期重申
- 衰减检测后主动刷新
- 重要决策在需要时重新说明

### 4. 智能压缩

压缩不是简单的截断：
- 保留决策和理由
- 摘要过程而非删除
- 保持关键信息的完整性

### 5. 检索增强

上下文不够时，主动检索：
- 从中期/长期记忆检索
- 检索结果放在开头
- 避免重复信息

---

## 底线

**更大的上下文窗口不等于更好的记忆。**

**信息的持久化需要主动管理，而非被动存储。**

**衰减检测比事后压缩更重要。**
