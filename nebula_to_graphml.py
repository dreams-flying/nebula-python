#!/usr/bin/env python3
"""
从 Nebula 图数据库导出数据到 GraphML 文件

该脚本从 Nebula Graph 中读取节点和边数据，并将其导出为 GraphML 格式。
"""

import networkx as nx
from nebula3.gclient.net import ConnectionPool
from nebula3.Config import Config


def export_nebula_to_graphml(
    nebula_host='172.16.102.190',
    nebula_port=9669,
    username='root',
    password='nebula',
    space_name='law_space',
    tag_name='entity',
    edge_name='relation',
    output_file='output.graphml'
):
    """
    从 Nebula Graph 导出数据到 GraphML 文件

    参数:
        nebula_host: Nebula Graph 服务器地址
        nebula_port: Nebula Graph 端口
        username: 用户名
        password: 密码
        space_name: 图空间名称
        tag_name: 节点TAG名称
        edge_name: 边类型名称
        output_file: 输出的 GraphML 文件路径
    """

    # ====== 1. 初始化 Nebula 连接 ======
    print(f"🔗 正在连接到 Nebula Graph ({nebula_host}:{nebula_port})...")
    config = Config()
    config.max_connection_pool_size = 5
    connection_pool = ConnectionPool()

    if not connection_pool.init([(nebula_host, nebula_port)], config):
        raise RuntimeError("❌ 无法连接到 Nebula Graph")

    session = connection_pool.get_session(username, password)

    try:
        # ====== 2. 切换到指定图空间 ======
        print(f"📂 切换到图空间: {space_name}")
        use_space_query = f'USE {space_name};'
        result = session.execute(use_space_query)

        if not result.is_succeeded():
            raise RuntimeError(f"❌ 无法使用图空间 {space_name}: {result.error_msg()}")

        # ====== 3. 创建 NetworkX 图对象 ======
        print("🔨 创建图对象...")
        G = nx.MultiDiGraph()  # 使用有向多重图以支持多条边

        # ====== 4. 查询并添加所有节点 ======
        print(f"📥 正在查询节点 (TAG: {tag_name})...")

        # 查询所有节点
        vertex_query = f'''
        MATCH (n:{tag_name})
        RETURN id(n) AS vid,
               n.{tag_name}.entity_type AS entity_type,
               n.{tag_name}.description AS description,
               n.{tag_name}.source_id AS source_id
        '''

        result = session.execute(vertex_query)

        if not result.is_succeeded():
            raise RuntimeError(f"❌ 查询节点失败: {result.error_msg()}")

        vertex_count = 0
        for row in result:
            # 将 row 转换为列表以便访问
            values = list(row)
            vid = values[0].cast()
            entity_type = values[1].cast() if not values[1].is_null() else ''
            description = values[2].cast() if not values[2].is_null() else ''
            source_id = values[3].cast() if not values[3].is_null() else ''

            # 添加节点到 NetworkX 图
            G.add_node(
                vid,
                entity_type=entity_type,
                description=description,
                source_id=source_id
            )
            vertex_count += 1

        print(f"✅ 成功读取 {vertex_count} 个节点")

        # ====== 5. 查询并添加所有边 ======
        print(f"📥 正在查询边 (EDGE: {edge_name})...")

        # 查询所有边
        edge_query = f'''
        MATCH (s)-[e:{edge_name}]->(d)
        RETURN id(s) AS src,
               id(d) AS dst,
               e.weight AS weight,
               e.description AS description,
               e.source_id AS source_id,
               e.order_num AS order_num
        '''

        result = session.execute(edge_query)

        if not result.is_succeeded():
            raise RuntimeError(f"❌ 查询边失败: {result.error_msg()}")

        edge_count = 0
        for row in result:
            # 将 row 转换为列表以便访问
            values = list(row)
            src = values[0].cast()
            dst = values[1].cast()
            weight = values[2].cast() if not values[2].is_null() else 0.0
            description = values[3].cast() if not values[3].is_null() else ''
            source_id = values[4].cast() if not values[4].is_null() else ''
            order_num = values[5].cast() if not values[5].is_null() else 0

            # 添加边到 NetworkX 图
            G.add_edge(
                src,
                dst,
                weight=float(weight),
                description=description,
                source_id=source_id,
                order=int(order_num)  # GraphML中使用'order'而非'order_num'
            )
            edge_count += 1

        print(f"✅ 成功读取 {edge_count} 条边")

        # ====== 6. 导出到 GraphML 文件 ======
        print(f"💾 正在导出到 {output_file}...")
        nx.write_graphml(G, output_file, encoding='utf-8', prettyprint=True)

        print(f"✅ 导出完成！")
        print(f"   - 节点数: {vertex_count}")
        print(f"   - 边数: {edge_count}")
        print(f"   - 文件: {output_file}")

    finally:
        # ====== 7. 清理资源 ======
        session.release()
        connection_pool.close()
        print("🔒 连接已关闭")


if __name__ == '__main__':
    import argparse

    # 命令行参数解析
    parser = argparse.ArgumentParser(
        description='从 Nebula Graph 导出数据到 GraphML 文件'
    )
    parser.add_argument(
        '--host',
        default='172.16.102.190',
        help='Nebula Graph 服务器地址 (默认: 172.16.102.190)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=9669,
        help='Nebula Graph 端口 (默认: 9669)'
    )
    parser.add_argument(
        '--user',
        default='root',
        help='用户名 (默认: root)'
    )
    parser.add_argument(
        '--password',
        default='nebula',
        help='密码 (默认: nebula)'
    )
    parser.add_argument(
        '--space',
        default='law_space',
        help='图空间名称 (默认: law_space)'
    )
    parser.add_argument(
        '--tag',
        default='entity',
        help='节点TAG名称 (默认: entity)'
    )
    parser.add_argument(
        '--edge',
        default='relation',
        help='边类型名称 (默认: relation)'
    )
    parser.add_argument(
        '--output',
        default='exported_graph.graphml',
        help='输出的 GraphML 文件路径 (默认: exported_graph.graphml)'
    )

    args = parser.parse_args()

    # 执行导出
    try:
        export_nebula_to_graphml(
            nebula_host=args.host,
            nebula_port=args.port,
            username=args.user,
            password=args.password,
            space_name=args.space,
            tag_name=args.tag,
            edge_name=args.edge,
            output_file=args.output
        )
    except Exception as e:
        print(f"\n❌ 导出失败: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
