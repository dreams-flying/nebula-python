# -*- coding: utf-8 -*-
"""
GraphML 数据导入 Nebula Graph 的改进版本
修复了字符转义、批量插入、USE 语句重复等问题
"""

import re
import time
import networkx as nx
from nebula3.gclient.net import ConnectionPool
from nebula3.Config import Config


def escape_string(s: str) -> str:
    """
    转义字符串中的特殊字符，防止 NGQL 语法错误
    """
    if not isinstance(s, str):
        return str(s)
    # 转义反斜杠、双引号、换行符、回车符、制表符
    s = s.replace('\\', '\\\\')
    s = s.replace('"', '\\"')
    s = s.replace('\n', '\\n')
    s = s.replace('\r', '\\r')
    s = s.replace('\t', '\\t')
    return s


def wait_for_space(session, space_name: str, timeout: int = 30):
    """
    等待 Nebula 空间创建完成并可被 USE。
    """
    print(f"⏳ 等待空间 {space_name} 创建完成...")
    for i in range(timeout):
        res = session.execute("SHOW SPACES;")
        if res.is_succeeded():
            try:
                spaces = [row.values[0].get_sVal().decode("utf-8") for row in res.rows()]
            except Exception:
                spaces = [str(row) for row in res.rows()]

            if space_name in spaces:
                # 二次确认：尝试 USE 一次
                test_res = session.execute(f"USE {space_name};")
                if test_res.is_succeeded():
                    print(f"✅ 空间 {space_name} 已可用！")
                    return True

        time.sleep(1)
        if (i + 1) % 5 == 0:
            print(f"   等待中...({i+1}/{timeout}s)")

    print(f"❌ 空间 {space_name} 在 {timeout}s 内未能就绪")
    return False


def wait_for_schema(session, space_name: str, tag_name: str, edge_name: str, timeout: int = 30, extra_wait: int = 10):
    """
    等待 Nebula 的 TAG/EDGE schema 同步

    Args:
        session: Nebula session
        space_name: 空间名称
        tag_name: TAG 名称
        edge_name: EDGE 名称
        timeout: 最大等待时间（秒）
        extra_wait: Schema 检测成功后的额外等待时间（秒），确保完全同步到存储节点
    """
    print(f"⏳ 等待 Schema 同步（TAG={tag_name}, EDGE={edge_name}）...")

    for i in range(timeout):
        tag_res = session.execute("SHOW TAGS;")
        edge_res = session.execute("SHOW EDGES;")

        def parse_rows(res):
            try:
                return [row.values[0].get_sVal().decode("utf-8") for row in res.rows()]
            except Exception:
                return [str(row) for row in res.rows()]

        tags = parse_rows(tag_res) if tag_res.is_succeeded() else []
        edges = parse_rows(edge_res) if edge_res.is_succeeded() else []

        if tag_name in tags and edge_name in edges:
            print(f"✅ Schema 已在元数据中找到！")
            print(f"⏳ 额外等待 {extra_wait}s 以确保同步到所有存储节点...")
            time.sleep(extra_wait)

            # 验证 Schema 是否真的可用，尝试执行 DESCRIBE
            desc_tag = session.execute(f"DESCRIBE TAG {tag_name};")
            desc_edge = session.execute(f"DESCRIBE EDGE {edge_name};")

            if desc_tag.is_succeeded() and desc_edge.is_succeeded():
                print(f"✅ Schema 已完全同步并可用！")
                return True
            else:
                print(f"⚠️  Schema 尚未完全同步，继续等待...")

        time.sleep(1)
        if (i + 1) % 5 == 0:
            print(f"   等待中...({i+1}/{timeout}s)")

    print(f"❌ Schema 在 {timeout}s 内未能同步")
    return False


def batch_insert_vertices(session, vertices_data, batch_size=100):
    """
    批量插入节点
    """
    total = len(vertices_data)
    print(f"📝 开始插入 {total} 个节点（批量大小: {batch_size}）...")

    success_count = 0
    fail_count = 0

    for i in range(0, total, batch_size):
        batch = vertices_data[i:i + batch_size]

        # 构建批量插入语句
        values_parts = []
        for node_id, attrs in batch:
            entity_type = escape_string(attrs.get('entity_type', ''))
            description = escape_string(attrs.get('description', ''))
            source_id = escape_string(attrs.get('source_id', ''))

            values_parts.append(
                f'"{escape_string(node_id)}":("{entity_type}", "{description}", "{source_id}")'
            )

        ngql = f'INSERT VERTEX entity(entity_type, description, source_id) VALUES {", ".join(values_parts)};'

        result = session.execute(ngql)
        if result.is_succeeded():
            success_count += len(batch)
            print(f"   ✓ 已插入 {min(i + batch_size, total)}/{total} 个节点")
        else:
            fail_count += len(batch)
            print(f"   ✗ 批次 {i//batch_size + 1} 失败: {result.error_msg()}")

    print(f"✅ 节点插入完成！成功: {success_count}, 失败: {fail_count}")
    return success_count, fail_count


def batch_insert_edges(session, edges_data, batch_size=100):
    """
    批量插入边
    """
    total = len(edges_data)
    print(f"📝 开始插入 {total} 条边（批量大小: {batch_size}）...")

    success_count = 0
    fail_count = 0

    for i in range(0, total, batch_size):
        batch = edges_data[i:i + batch_size]

        # 构建批量插入语句
        values_parts = []
        for src, dst, attrs in batch:
            weight = attrs.get('weight', 0.0)
            description = escape_string(attrs.get('description', ''))
            source_id = escape_string(attrs.get('source_id', ''))
            order_num = int(attrs.get('order', 0))

            values_parts.append(
                f'"{escape_string(src)}"->"{escape_string(dst)}":({weight}, "{description}", "{source_id}", {order_num})'
            )

        ngql = f'INSERT EDGE relation(weight, description, source_id, order_num) VALUES {", ".join(values_parts)};'

        result = session.execute(ngql)
        if result.is_succeeded():
            success_count += len(batch)
            print(f"   ✓ 已插入 {min(i + batch_size, total)}/{total} 条边")
        else:
            fail_count += len(batch)
            print(f"   ✗ 批次 {i//batch_size + 1} 失败: {result.error_msg()}")

    print(f"✅ 边插入完成！成功: {success_count}, 失败: {fail_count}")
    return success_count, fail_count


def main():
    """
    主函数：从 GraphML 导入数据到 Nebula Graph
    """
    # ====== 配置参数 ======
    GRAPHML_FILE = "/u01/liruiqun/nlplab/test_data/graph_chunk_entity_relation.graphml"
    NEBULA_HOST = "172.16.102.190"
    NEBULA_PORT = 9669
    NEBULA_USER = "root"
    NEBULA_PASSWORD = "nebula"
    SPACE_NAME = "law_space"
    BATCH_SIZE = 50  # 批量插入大小，可根据实际情况调整

    print("=" * 60)
    print("GraphML 数据导入 Nebula Graph")
    print("=" * 60)

    # ====== 1. 加载 GraphML 文件 ======
    print(f"\n📂 加载 GraphML 文件: {GRAPHML_FILE}")
    try:
        graph = nx.read_graphml(GRAPHML_FILE)
        node_count = graph.number_of_nodes()
        edge_count = graph.number_of_edges()
        print(f"✅ 加载成功！节点数: {node_count}, 边数: {edge_count}")
    except Exception as e:
        print(f"❌ 加载 GraphML 文件失败: {e}")
        return False

    # ====== 2. 初始化 Nebula 连接 ======
    print(f"\n🔌 连接到 Nebula Graph: {NEBULA_HOST}:{NEBULA_PORT}")
    config = Config()
    config.max_connection_pool_size = 5
    connection_pool = ConnectionPool()

    try:
        if not connection_pool.init([(NEBULA_HOST, NEBULA_PORT)], config):
            print("❌ 连接池初始化失败")
            return False

        session = connection_pool.get_session(NEBULA_USER, NEBULA_PASSWORD)
        if session is None:
            print("❌ 获取会话失败")
            return False

        print("✅ 连接成功！")
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False

    try:
        # ====== 3. 验证空间名称 ======
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", SPACE_NAME):
            raise ValueError(f"Invalid space name: {SPACE_NAME}")

        # ====== 4. 创建图空间 ======
        print(f"\n🏗️  创建图空间: {SPACE_NAME}")
        create_space = f'''
        CREATE SPACE IF NOT EXISTS {SPACE_NAME}(
            partition_num=10,
            replica_factor=1,
            vid_type=FIXED_STRING(256)
        );
        '''

        res = session.execute(create_space)
        if not res.is_succeeded():
            print(f"❌ 创建空间失败: {res.error_msg()}")
            return False

        # 等待空间创建完成
        if not wait_for_space(session, SPACE_NAME):
            raise RuntimeError(f"空间 '{SPACE_NAME}' 同步超时！")

        # ====== 5. 使用图空间 ======
        res = session.execute(f'USE {SPACE_NAME};')
        if not res.is_succeeded():
            raise RuntimeError(f"无法使用空间 {SPACE_NAME}: {res.error_msg()}")
        print(f"✅ 已切换到空间 {SPACE_NAME}")

        # ====== 6. 创建 Schema ======
        print("\n🏗️  创建 Schema（TAG 和 EDGE）...")

        # 创建 TAG
        create_tag = '''
        CREATE TAG IF NOT EXISTS entity(
            entity_type string,
            description string,
            source_id string
        );
        '''
        res = session.execute(create_tag)
        if not res.is_succeeded():
            print(f"❌ 创建 TAG 失败: {res.error_msg()}")
            return False

        # 创建 EDGE
        create_edge = '''
        CREATE EDGE IF NOT EXISTS relation(
            weight double,
            description string,
            source_id string,
            order_num int
        );
        '''
        res = session.execute(create_edge)
        if not res.is_succeeded():
            print(f"❌ 创建 EDGE 失败: {res.error_msg()}")
            return False

        print("✅ Schema 创建成功！")

        # 等待 Schema 同步
        if not wait_for_schema(session, SPACE_NAME, "entity", "relation"):
            raise RuntimeError("Schema 未在超时时间内同步！")

        # ====== 7. 准备数据 ======
        print("\n📊 准备数据...")
        vertices_data = list(graph.nodes(data=True))
        edges_data = list(graph.edges(data=True))

        # ====== 8. 批量插入节点 ======
        print("\n" + "=" * 60)
        v_success, v_fail = batch_insert_vertices(session, vertices_data, BATCH_SIZE)

        # ====== 9. 批量插入边 ======
        print("\n" + "=" * 60)
        e_success, e_fail = batch_insert_edges(session, edges_data, BATCH_SIZE)

        # ====== 10. 总结 ======
        print("\n" + "=" * 60)
        print("📈 导入完成！")
        print(f"   节点: {v_success}/{node_count} 成功, {v_fail} 失败")
        print(f"   边:   {e_success}/{edge_count} 成功, {e_fail} 失败")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        # 清理资源
        session.release()
        connection_pool.close()
        print("\n🔌 连接已关闭")


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
