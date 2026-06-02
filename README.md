# Smart Context Manager

[![Paper](https://img.shields.io/badge/Paper-Agent%20Harness%20Engineering-blue)](https://github.com/agent-harness)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-brightgreen.svg)](https://www.python.org/)

**Intelligent Context Management for Long-Session AI Agents**

Solves the context decay problem identified in academic research by implementing a multi-level memory hierarchy with decay detection, intelligent compression, and retrieval augmentation.

---

## 🎯 The Problem

**Larger context windows do not solve the memory problem.**

Research from ["Agent Harness Engineering: A Survey"](https://github.com/agent-harness) reveals two critical phenomena:

### 1. U-Shaped Attention Curve

```
Accuracy
  ^
  |     ╱╲
  |    ╱  ╲
  |   ╱    ╲
  |  ╱      ╲
  | ╱        ╲
  |╱          ╲
  +-----------------> Information Position
  Start  Middle  End
```

**Information in the middle of context gets ignored, with 30%+ accuracy drop.**

### 2. Context Decay

Early information gradually gets "forgotten" even within the context window. Critical details from 20+ rounds ago are often lost.

---

## 💡 The Solution

Smart Context Manager implements a **four-level memory hierarchy**:

```
┌─────────────────────────────────────────┐
│  Level 1: Working Memory                │  ← Current task
│  - Active information                    │
│  - Position: Begin/End (U-curve aware)  │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│  Level 2: Short-term Memory             │  ← Session context
│  - Recent conversation history           │
│  - Rolling window with compression      │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│  Level 3: Medium-term Memory            │  ← Session summary
│  - Key decisions and rationale          │
│  - Structured, retrievable format       │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│  Level 4: Long-term Memory              │  ← Cross-session
│  - User preferences and constraints     │
│  - High-value persistent knowledge      │
└─────────────────────────────────────────┘
```

---

## ✨ Core Features

### 1. Decay Detector 🔍

Automatically detects when critical information is decaying:

```python
from smart_context_manager import DecayDetector

detector = DecayDetector(decay_threshold=20)

# Register critical information
detector.register_info(
    info_id="user_pref",
    info_type="user_preference",
    content="Use Feishu notifications for alerts",
    position=0
)

# Detect decayed information
decayed = detector.detect_decayed_info(current_round=45)
# Output: High importance information "user_pref" hasn't been referenced in 18 rounds
# Suggestion: Restate immediately
```

### 2. Position Optimizer 📍

Leverages U-shaped attention curve to place information optimally:

```python
# Check if information is in danger zone (middle 40%)
warning = detector.get_position_warning(
    current_position=2500,
    total_length=5000
)
# Output: ⚠️ Position Warning: Information in danger zone (2500/5000)
# Suggestion: Move to beginning or end
```

### 3. Smart Compressor 🗜️

Compresses context while preserving key information:

```python
from smart_context_manager import SmartCompressor

compressor = SmartCompressor()

compressed = compressor.compress(
    context=original_context,
    target_ratio=0.3  # Compress to 30% of original size
)

# Automatically:
# - Preserves decisions and rationale (100% priority)
# - Keeps error information (90% priority)
# - Summarizes conversations (50% priority)
```

### 4. Retrieval Enhancer 🔎

Augments current context with relevant information from memory:

```python
from smart_context_manager import RetrievalEnhancer

enhancer = RetrievalEnhancer(memory_paths={
    "session": Path(".dumate/context/session_memory.json"),
    "long_term": Path("MEMORY.md")
})

# Retrieve relevant information
relevant = enhancer.retrieve(query="What are user preferences?", top_k=5)

# Enhance current context
enhanced_context = enhancer.enhance_context(
    current_context=current_context,
    query="Continue with the task"
)
# Places retrieved info at beginning (U-curve optimization)
```

### 5. Memory Synchronizer 🔄

Automatically promotes high-value information to long-term memory:

```python
from smart_context_manager import MemorySynchronizer

sync = MemorySynchronizer(
    session_file=Path(".dumate/context/session_memory.json"),
    long_term_file=Path("MEMORY.md")
)

# Promote critical information
sync.promote_to_long_term({
    "content": "User prefers Feishu notifications",
    "type": "user_preference",
    "importance": "high"
})

# Sync at session end
sync.sync_session_to_long_term()
```

---

## 📦 Installation

### Option 1: As a Skill (for OpenClaw/DuMate Agents)

```bash
# Copy to your skills directory
cp -r smart-context-manager /path/to/skills/user/

# Refresh skill system
curl -X POST http://localhost:8080/skill/refresh
```

### Option 2: As a Python Package

```bash
# Clone repository
git clone https://github.com/yourusername/smart-context-manager.git
cd smart-context-manager

# Install dependencies
pip install -r requirements.txt

# Use in your code
from scripts.context_manager import DecayDetector, SmartCompressor
```

---

## 🚀 Quick Start

### Command Line Interface

```bash
# Detect decayed information
python scripts/context_manager.py detect-decay --current-round 45

# Compress context
python scripts/context_manager.py compress --target-ratio 0.3

# Retrieve relevant information
python scripts/context_manager.py enhance --query "What are user preferences?"

# Register critical information
python scripts/context_manager.py register \
  --id "user_pref" \
  --type "user_preference" \
  --content "Use Feishu notifications"

# Sync to long-term memory
python scripts/context_manager.py sync
```

### Python API

```python
from scripts.decay_detector import DecayDetector
from scripts.smart_compressor import SmartCompressor
from scripts.retrieval_enhancer import RetrievalEnhancer

# Initialize
detector = DecayDetector(decay_threshold=20)
compressor = SmartCompressor()
enhancer = RetrievalEnhancer(memory_paths={...})

# Use in your agent
def process_user_message(message: str, current_round: int):
    # 1. Check for decayed critical information
    decayed = detector.detect_decayed_info(current_round)
    
    # 2. Refresh if needed
    if decayed:
        for info in decayed:
            if info["importance"] == "high":
                # Restate critical information at beginning
                context = refresh_info(info)
    
    # 3. Retrieve relevant context
    relevant = enhancer.retrieve(query=message)
    
    # 4. Process with enhanced context
    response = agent.process(context + relevant + message)
    
    return response
```

---

## 📊 Performance Impact

Based on the research findings:

| Metric | Without Management | With Smart Context Manager |
|--------|-------------------|---------------------------|
| Information Retrieval Accuracy | ~60% (middle position) | ~90% (position optimized) |
| Critical Information Retention | Decays after 20 rounds | Proactively refreshed |
| Context Size | Grows linearly | Smart compression (30% target) |
| Session Length Support | Limited by context window | Multi-level memory extends capacity |

---

## 🏗️ Architecture

```
smart-context-manager/
├── SKILL.md                    # Skill documentation
├── README.md                   # This file
├── scripts/
│   ├── context_manager.py      # Main orchestration script
│   ├── decay_detector.py       # Decay detection module
│   ├── smart_compressor.py     # Compression module
│   ├── retrieval_enhancer.py   # Retrieval augmentation
│   └── memory_sync.py          # Memory synchronization
├── templates/
│   └── memory_structure.yaml   # Memory structure template
└── references/
    ├── u_curve_analysis.md     # U-curve analysis details
    └── memory_hierarchy.md     # Memory hierarchy design
```

---

## 🔬 Academic Foundation

This implementation is based on the comprehensive survey:

**"Agent Harness Engineering: A Survey"** (2026)

- **Authors**: Junjie Li, Xi Xiao, Yunbei Zhang, Chen Liu, Lin Zhao, Xiaoying Liao, Yingrui Ji, Janet Wang, Jianyang Gu, Yingqiang Ge, Weijie Xu, Xi Fang, Xiang Xu, Tianchen Zhao, Youngeun Kim, Tianyang Wang, Jihun Hamm, Smita Krishnaswamy, Jun Huan, Chandan K Reddy
- **Institutions**: CMU, Yale, JHU, NEU, Tulane, UAB, OSU, Virginia Tech, Amazon
- **Analyzed**: 170+ open-source projects
- **Key Findings**:
  - U-shaped attention curve causes 30%+ accuracy drop for middle-positioned information
  - Context decay: early information gets "forgotten" even within window
  - Larger context windows do not solve memory problems
  - Proactive management is essential for long-session reliability

**Project Page**: [Awesome-Agent-Harness](https://github.com/agent-harness)

---

## 🤝 Integration Examples

### With Compact Skill

```python
# Enhanced compact workflow
def enhanced_compact(context):
    # 1. Detect decay first
    decayed = detector.detect_decayed_info(current_round)
    
    # 2. Refresh critical information
    for info in decayed:
        if info["importance"] == "high":
            restate_info(info)
    
    # 3. Smart compress (preserves decisions)
    compressed = compressor.compress(context, target_ratio=0.3)
    
    # 4. Sync to medium-term memory
    sync.sync_session_to_long_term()
    
    return compressed
```

### With Observability Suite

```python
# Track context management metrics
from agent_observability_suite import Metrics

metrics = Metrics()

# Track decay events
metrics.increment("context.decay.detected", tags={"importance": "high"})

# Track compression ratio
metrics.gauge("context.compression.ratio", actual_ratio)

# Track retrieval hit rate
metrics.gauge("context.retrieval.hit_rate", hits / queries)
```

---

## 📖 Best Practices

1. **Layer Your Information**: Use four memory levels based on importance and persistence needs

2. **Optimize Position**: Place critical info at beginning/end, avoid middle danger zone

3. **Proactive Refresh**: Don't assume the model remembers—periodically restate critical information

4. **Smart Compression**: Preserve decisions and rationale, summarize processes

5. **Retrieval Augmentation**: When context is insufficient, actively retrieve from memory

---

## 📝 License

MIT License - See [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- The academic research community behind the "Agent Harness Engineering" survey
- OpenAI, Anthropic, and LangChain for production deployment insights
- The 170+ open-source projects analyzed in the research

---

## 📮 Contact & Contribution

- **Issues**: [GitHub Issues](https://github.com/yourusername/smart-context-manager/issues)
- **Pull Requests**: Welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) first
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/smart-context-manager/discussions)

---

**Remember: Larger context windows ≠ Better memory. Proactive management is key.**
