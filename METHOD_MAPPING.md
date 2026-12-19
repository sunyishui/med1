# 五篇 P0 方法对应表

依据 Wu 等 [ACL 2025 正文和附录](https://aclanthology.org/2025.acl-long.1381.pdf)，官方 d8040c7485ffbc74ef3cce07492beabb68ae150b。旧版指 medgraph 2dc7f8f17745b90867b84cb649141b019be307df。以下仅谈 P0。

|论文方法|出处|官方位置|本轮位置|来源|证据与状态|
|---|---|---|---|---|---|
|命题及归块|2.1.1、附录 A|data_chunk.run_chunk、agentic_chunker.AgenticChunker|live5.split|官方调用加段落记录、固定随机种子|首段请求未到模型，未验收。官方逐条归块与附录缓冲细节仍需比较|
|抽取|2.1|creat_graph_with_description.extract_entities_with_description|graph5.replay、parse|官方原始调用及解析修复|check5 重放五篇，全部原结果相同。按块未运行|
|节点及有向边|2.1.2|create_neo4j_nodes_and_relationships、utils.ret_context|graph5.build|复用官方写库，以有向查询替换无向读出|verify5 核对 59 条方向与描述，未验证关键词推断谓词|
|引用|2.1.2|utils.ref_link|graph5.init、build|官方原始函数，数据和嵌入适配|replay5.json，中底及整篇顶中已实写。PrimeKG 缺文献参考句，UMLS 为候选|
|引用后识别关系|2.1.2|描述版入口没有相应条件化步骤|paper5.condition|论文补充|待运行。按实体附全部匹配中层 ID、名称与类型，不向模型发送 UMLS 原始数据|
|独立块图|2.1.2|creat_metagraph_with_description 合并块|paper5.execute|编排适配，按 PMID 和序号区分|未实跑|
|标签聚合|2.2.1、附录|summerize.py 部分类别|paper5.tags、tag_tree.py|论文补充及旧版复用|tagcheck5 仅测旧摘要首层。十类为实现选择，非完整标准目录|
|下降与回升|2.2.2|retrieve.seq_ret 不承担此流程|TagTree.route、refine|旧版复用|未实跑，不使用文献评分作为替代|
|局部检索|2.2、实验设置|无等价完整入口|entity_retrieval.py、graph5.local|旧版复用|给定整篇图五题真实排序，尚未接真实标签路径|

每层两两比较标签集合，取各标签向量余弦的跨集合平均。前 20% 向上取整、边界含并列、组内全对过线、最多 12 层、孤立项保留均为旧版的具体处理。问答拟沿选中父链逆序修订。三层来源图与标签层次分开。
