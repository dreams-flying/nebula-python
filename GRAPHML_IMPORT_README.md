# GraphML 导入 Nebula Graph - 修复说明

## 主要修复内容

### 1. **重复 USE 语句问题（关键修复）**
**原问题：**
```python
# 每次插入都执行 USE，会导致性能问题和潜在错误
ngql = f'''
USE {space_name};
INSERT VERTEX entity(...) VALUES ...;
'''
```

**修复方案：**
```python
# 只在开始时 USE 一次空间
session.execute(f'USE {SPACE_NAME};')

# 后续直接执行插入语句，不再重复 USE
ngql = f'INSERT VERTEX entity(...) VALUES ...;'
```

### 2. **字符转义不完善**
**原问题：**
```python
# 只替换双引号为单引号，可能导致语法错误
description = attrs.get('description', '').replace('"', "'")
```

**修复方案：**
```python
def escape_string(s: str) -> str:
    """完整的字符转义函数"""
    s = s.replace('\\', '\\\\')  # 反斜杠
    s = s.replace('"', '\\"')     # 双引号
    s = s.replace('\n', '\\n')    # 换行符
    s = s.replace('\r', '\\r')    # 回车符
    s = s.replace('\t', '\\t')    # 制表符
    return s
```

### 3. **批量插入提升性能**
**原问题：**
```python
# 逐条插入，性能差
for node_id, attrs in graph.nodes(data=True):
    ngql = f'INSERT VERTEX entity(...) VALUES "{node_id}":(...);'
    session.execute(ngql)  # 每次一条
```

**修复方案：**
```python
# 批量插入，大幅提升性能
def batch_insert_vertices(session, vertices_data, batch_size=100):
    for i in range(0, total, batch_size):
        batch = vertices_data[i:i + batch_size]
        # 构建批量插入语句
        values_parts = [...]
        ngql = f'INSERT VERTEX entity(...) VALUES {", ".join(values_parts)};'
        session.execute(ngql)  # 一次插入多条
```

### 4. **VID 长度问题**
**原问题：**
```python
# FIXED_STRING(100) 对中文字符可能不够
vid_type=FIXED_STRING(100)
```

**修复方案：**
```python
# 增加到 256，更安全地处理中文和长字符串
vid_type=FIXED_STRING(256)
```

### 5. **改进的错误处理和日志**
- 添加了详细的进度提示
- 统计成功/失败数量
- 更友好的错误信息
- 添加了异常追踪

## 使用方法

### 1. 安装依赖
```bash
pip install nebula3-python networkx
```

### 2. 修改配置参数
编辑 `import_graphml_fixed.py` 文件中的配置：

```python
# ====== 配置参数 ======
GRAPHML_FILE = "/path/to/your/graph.graphml"  # GraphML 文件路径
NEBULA_HOST = "172.16.102.190"                # Nebula 主机地址
NEBULA_PORT = 9669                            # Nebula 端口
NEBULA_USER = "root"                          # 用户名
NEBULA_PASSWORD = "nebula"                    # 密码
SPACE_NAME = "law_space"                      # 图空间名称
BATCH_SIZE = 50                               # 批量插入大小
```

### 3. 运行脚本
```bash
python import_graphml_fixed.py
```

## 性能优化建议

### 批量大小调整
根据数据量和网络情况调整 `BATCH_SIZE`：

| 数据量 | 推荐 BATCH_SIZE | 说明 |
|--------|----------------|------|
| < 1000 | 50-100 | 小数据集，快速完成 |
| 1000-10000 | 100-200 | 中等数据集，平衡性能 |
| > 10000 | 200-500 | 大数据集，最大化吞吐量 |

**注意：** 批量过大可能导致：
- 单个请求超时
- 内存占用过高
- 网络传输失败

### 其他优化建议

1. **增加连接池大小**（多线程场景）：
```python
config.max_connection_pool_size = 10
```

2. **调整超时时间**：
```python
# 对于大数据集，可能需要更长的 Schema 同步时间
wait_for_schema(session, SPACE_NAME, "entity", "relation", timeout=60)
```

3. **使用 SessionPool**（高并发场景）：
```python
from nebula3.gclient.net.SessionPool import SessionPool
session_pool = SessionPool("root", "nebula", SPACE_NAME, [(NEBULA_HOST, NEBULA_PORT)])
```

## 常见问题

### Q1: 出现 "SemanticError: Space not found" 错误
**原因：** Space 尚未同步完成
**解决：** 增加 `wait_for_space` 的超时时间

### Q2: 中文字符显示乱码
**原因：** 文件编码问题
**解决：** 确保 GraphML 文件使用 UTF-8 编码

### Q3: 批量插入部分失败
**原因：** 可能包含重复的 VID 或无效字符
**解决：** 检查失败批次的数据，使用 `escape_string` 函数

### Q4: 插入速度慢
**原因：** 批量大小太小或网络延迟
**解决：** 增加 `BATCH_SIZE` 或检查网络连接

## 示例输出

```
============================================================
GraphML 数据导入 Nebula Graph
============================================================

📂 加载 GraphML 文件: /path/to/graph.graphml
✅ 加载成功！节点数: 2, 边数: 1

🔌 连接到 Nebula Graph: 172.16.102.190:9669
✅ 连接成功！

🏗️  创建图空间: law_space
⏳ 等待空间 law_space 创建完成...
✅ 空间 law_space 已可用！
✅ 已切换到空间 law_space

🏗️  创建 Schema（TAG 和 EDGE）...
✅ Schema 创建成功！
⏳ 等待 Schema 同步（TAG=entity, EDGE=relation）...
✅ Schema 已同步完成！

📊 准备数据...

============================================================
📝 开始插入 2 个节点（批量大小: 50）...
   ✓ 已插入 2/2 个节点
✅ 节点插入完成！成功: 2, 失败: 0

============================================================
📝 开始插入 1 条边（批量大小: 50）...
   ✓ 已插入 1/1 条边
✅ 边插入完成！成功: 1, 失败: 0

============================================================
📈 导入完成！
   节点: 2/2 成功, 0 失败
   边:   1/1 成功, 0 失败
============================================================

🔌 连接已关闭
```

## 代码结构

```
import_graphml_fixed.py
├── escape_string()           # 字符转义函数
├── wait_for_space()          # 等待空间同步
├── wait_for_schema()         # 等待 Schema 同步
├── batch_insert_vertices()   # 批量插入节点
├── batch_insert_edges()      # 批量插入边
└── main()                    # 主函数
```

## 与原代码的对比

| 特性 | 原代码 | 修复后 |
|------|--------|--------|
| USE 语句 | 每次插入都执行 | 只执行一次 |
| 字符转义 | 仅双引号 | 完整转义 |
| 插入方式 | 逐条插入 | 批量插入 |
| 错误处理 | 简单打印 | 统计和详细日志 |
| VID 长度 | 100 | 256 |
| 性能 | 较慢 | 大幅提升 |
| 可维护性 | 一般 | 良好 |

## 技术细节

### GraphML 属性映射
GraphML 文件中定义的键会被 networkx 自动映射到节点/边属性：

```xml
<key id="d0" for="node" attr.name="entity_type" attr.type="string"/>
<!-- networkx 会将 d0 映射为 entity_type 属性 -->
```

访问时直接使用属性名：
```python
attrs.get('entity_type')  # 正确
attrs.get('d0')          # 错误
```

### Nebula Graph 数据类型对应
| GraphML | Nebula Graph |
|---------|--------------|
| string  | string       |
| double  | double       |
| long    | int          |

## 许可证
Apache 2.0 License
