D:\1-文件\知识库文件\  # (已存在，你的数据源)
└── paddle-ocr-pipeline/      # 新项目根目录（建议在WSL中创建，如 `/home/lh/ocr_project`）
    ├── configs/              # 配置文件
    │   ├── __init__.py
    │   ├── paths.yaml        # 所有路径配置
    │   └── llm_models.yaml   # LLM模型配置
    ├── src/                  # 源代码
    │   ├── __init__.py
    │   ├── controllers/      # 主控制逻辑
    │   │   ├── __init__.py
    │   │   └── main_controller.py
    │   ├── processors/       # 各处理模块
    │   │   ├── __init__.py
    │   │   ├── pdf_processor.py
    │   │   ├── ocr_client.py
    │   │   ├── validators.py
    │   │   └── llm_client.py
    │   └── utils/            # 工具函数
    │       ├── __init__.py
    │       ├── file_utils.py
    │       └── logger.py
    ├── tests/                # 测试文件
    │   ├── __init__.py
    │   └── test_single_file.py
    ├── output/               # 处理结果输出（可.gitignore）
    ├── logs/                 # 日志文件（可.gitignore）
    ├── temp/                 # 临时文件（可.gitignore）
    ├── requirements.txt      # Python依赖列表
    ├── .env.example          # 环境变量示例
    ├── .gitignore           # Git忽略文件
    └── README.md            # 项目说明