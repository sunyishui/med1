# 本机 P0 复跑

从原实验工作区根目录运行，使用原项目 .venv 的 Python。以下是 PowerShell 命令。公开分支依赖本机已有适配层及授权数据，不能单独克隆后直接运行。

```powershell
$py='D:/ChatGPT/Projects/医疗/MedGraphRAG复现/.venv/Scripts/python.exe'
$env:OMP_NUM_THREADS='4'
$env:OPENBLAS_NUM_THREADS='1'
& $py -B -X utf8 outputs/p0/check5.py
& $py -B -X utf8 outputs/p0/graph5.py
& $py -B -X utf8 outputs/p0/verify5.py outputs/20261219-115519/result.json
& $py -B -X utf8 outputs/p0/tagcheck5.py
```

新回放请将 verify5 的时间目录改为本次输出目录。历史入口 outputs/run_batch.py 保持原样。模型恢复后先运行本机 probe5.py 确认模型列表，再执行下列主入口。此入口尚未完成验收。

```powershell
& $py -B -X utf8 outputs/p0/live5.py
```

配置模板见 p0.example.env，按需设置同名环境变量。适配目录默认上级 outputs，需原 experiment.py、LocalNeo.java、top.py、pilot.py、lab.py 及 work 下的 chain、proposal.json、已核验主机公钥、candidate5、历史缓存和 direct.json。原路径由 experiment.py 指定。凭据读取只在本机，认证文件不随仓库分发。

主入口先切五篇，再以最初两篇一题做单例，通过后单独启动五篇五题。每次建新库，使用 BGE CPU。新缓存 work/p0 基于模型、阶段、请求参数及版本计算键。拒绝超 3000 字符的抽取输入，超限及不完整返回要复核，禁止静默截断。模型单并发，传输超时 90 秒，每进程上限 700 次。检查 work/p0 下 events.jsonl、calls.jsonl 及各 PMID 文件，核对新 work/时间目录下的图、引用、条件化输入输出、tree.json 与逐题 qa 文件。成功需 result.json 的 exit 和 shutdown 均为 0，并人工核查输出。
