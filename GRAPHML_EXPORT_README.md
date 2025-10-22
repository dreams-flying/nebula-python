# Nebula Graph 到 GraphML 导出工具

该工具可以将 Nebula Graph 数据库中的数据导出为 GraphML 格式文件。

## 功能特性

- ✅ 从 Nebula Graph 读取节点和边数据
- ✅ 保留所有节点和边的属性
- ✅ 导出为标准 GraphML 格式
- ✅ 支持命令行参数配置
- ✅ 完整的错误处理

## 依赖要求

```bash
pip install nebula3-python networkx
```

## 使用方法

### 基本用法

使用默认参数导出数据：

```bash
python nebula_to_graphml.py
```

这将连接到默认的 Nebula Graph 实例 (`172.16.102.190:9669`)，从 `law_space` 图空间导出数据到 `exported_graph.graphml` 文件。

### 自定义参数

```bash
python nebula_to_graphml.py \
    --host 192.168.1.100 \
    --port 9669 \
    --user root \
    --password your_password \
    --space your_space_name \
    --tag your_tag_name \
    --edge your_edge_name \
    --output /path/to/output.graphml
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--host` | Nebula Graph 服务器地址 | `172.16.102.190` |
| `--port` | Nebula Graph 端口 | `9669` |
| `--user` | 用户名 | `root` |
| `--password` | 密码 | `nebula` |
| `--space` | 图空间名称 | `law_space` |
| `--tag` | 节点TAG名称 | `entity` |
| `--edge` | 边类型名称 | `relation` |
| `--output` | 输出文件路径 | `exported_graph.graphml` |

## 数据映射

### 节点属性映射

从 Nebula Graph 到 GraphML：

| Nebula 属性 | GraphML 属性 |
|-------------|--------------|
| `entity_type` | `entity_type` |
| `description` | `description` |
| `source_id` | `source_id` |

### 边属性映射

从 Nebula Graph 到 GraphML：

| Nebula 属性 | GraphML 属性 |
|-------------|--------------|
| `weight` | `weight` |
| `description` | `description` |
| `source_id` | `source_id` |
| `order_num` | `order` |

## 示例

### 示例 1: 导出默认配置

```bash
python nebula_to_graphml.py
```

输出：
```
🔗 正在连接到 Nebula Graph (172.16.102.190:9669)...
📂 切换到图空间: law_space
🔨 创建图对象...
📥 正在查询节点 (TAG: entity)...
✅ 成功读取 1000 个节点
📥 正在查询边 (EDGE: relation)...
✅ 成功读取 2500 条边
💾 正在导出到 exported_graph.graphml...
✅ 导出完成！
   - 节点数: 1000
   - 边数: 2500
   - 文件: exported_graph.graphml
🔒 连接已关闭
```

### 示例 2: 导出到指定文件

```bash
python nebula_to_graphml.py --output /tmp/my_graph.graphml
```

### 示例 3: 使用Python代码调用

```python
from nebula_to_graphml import export_nebula_to_graphml

export_nebula_to_graphml(
    nebula_host='192.168.1.100',
    nebula_port=9669,
    username='root',
    password='nebula',
    space_name='my_space',
    tag_name='person',
    edge_name='knows',
    output_file='my_graph.graphml'
)
```

## GraphML 文件格式

导出的 GraphML 文件符合标准 GraphML 规范，包含：

- **节点定义**：使用 `<node>` 标签，包含 `entity_type`、`description`、`source_id` 属性
- **边定义**：使用 `<edge>` 标签，包含 `weight`、`description`、`source_id`、`order` 属性
- **属性键定义**：使用 `<key>` 标签定义所有属性的类型

示例 GraphML 输出：

```xml
<?xml version='1.0' encoding='utf-8'?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns">
  <key id="d0" for="node" attr.name="entity_type" attr.type="string"/>
  <key id="d1" for="node" attr.name="description" attr.type="string"/>
  <key id="d2" for="node" attr.name="source_id" attr.type="string"/>
  <key id="d3" for="edge" attr.name="weight" attr.type="double"/>
  <key id="d4" for="edge" attr.name="description" attr.type="string"/>
  <key id="d5" for="edge" attr.name="source_id" attr.type="string"/>
  <key id="d6" for="edge" attr.name="order" attr.type="long"/>

  <graph edgedefault="directed">
    <node id="中华人民共和国">
      <data key="d0">组织</data>
      <data key="d1">中华人民共和国是本法的制定者...</data>
      <data key="d2">chunk-3be8a9b57fd7e9018ac9c680d7bf9279</data>
    </node>
    <!-- 更多节点... -->

    <edge source="中华人民共和国" target="宪法">
      <data key="d3">10.0</data>
      <data key="d4">中华人民共和国刑法的制定依据是宪法...</data>
      <data key="d5">chunk-3be8a9b57fd7e9018ac9c680d7bf9279</data>
      <data key="d6">1</data>
    </edge>
    <!-- 更多边... -->
  </graph>
</graphml>
```

## 错误处理

脚本包含完整的错误处理：

- ✅ 连接失败检测
- ✅ 图空间不存在检测
- ✅ 查询错误处理
- ✅ 空值处理
- ✅ 详细的错误消息和堆栈跟踪

## 性能考虑

- 对于大型图数据，查询可能需要一些时间
- 建议在非高峰时段运行导出操作
- 可以考虑添加分页查询以处理超大规模数据集

## 许可证

与 nebula-python 项目保持一致的开源许可证。

## 相关资源

- [Nebula Graph 官方文档](https://docs.nebula-graph.io/)
- [NetworkX 文档](https://networkx.org/)
- [GraphML 格式规范](http://graphml.graphdrawing.org/)
