# Windows 部署说明

本文档说明在 **Windows** 上复现并运行「医学图像处理AI智能体」环境与服务的步骤。

## 推荐流程（与自动脚本一致）

详细检查项与说明见 **[docs/部署前检查流程.md](docs/部署前检查流程.md)**。

顺序如下（脚本 `setup_and_run.bat` 会按此顺序执行）：

1. **检测是否已安装 Miniconda 或 Anaconda**（必须）  
   未检测到则提示安装，并建议使用「Anaconda Prompt」再运行。
2. **检测是否有 NVIDIA GPU**（非必须）  
   仅作提示，便于后续可选安装 CUDA 版 PyTorch；无 GPU 也可正常用 CPU 运行。
3. **使用 `environment.yml` 安装环境**  
   若环境 `Medical_Images` 已存在则直接使用，否则执行 `conda env create -f environment.yml`。
4. **激活环境并运行**  
   `conda activate Medical_Images` 后执行 `python scripts/run_server.py`。

**一键执行（Windows）**：在项目根目录双击或在「Anaconda Prompt」中运行：
```cmd
setup_and_run.bat
```

---

## 方式一：Conda 一键创建环境（推荐）

1. **安装 Miniconda 或 Anaconda**  
   若未安装：从 [Miniconda](https://docs.conda.io/en/latest/miniconda.html) 或 [Anaconda](https://www.anaconda.com/download) 下载 Windows 安装包并安装。

2. **打开 Anaconda Prompt（或 PowerShell / CMD）**，进入项目目录：
   ```cmd
   cd 你的项目路径\Medical_Images
   ```

3. **用 `environment.yml` 创建并激活环境**：
   ```cmd
   conda env create -f environment.yml
   conda activate Medical_Images
   ```

4. **（可选）使用 GPU**  
   若本机有 NVIDIA 显卡且已装 CUDA，可先创建上述环境后，再安装 GPU 版 PyTorch：
   ```cmd
   conda activate Medical_Images
   conda install pytorch torchvision pytorch-cuda=11.8 -c pytorch -c nvidia
   ```
   或到 [PyTorch 官网](https://pytorch.org) 选择 Windows + Pip + 对应 CUDA 版本，按页面命令安装。

5. **验证**：
   ```cmd
   python -c "import torch; print(torch.__version__); print('CUDA:', torch.cuda.is_available())"
   ```

6. **启动服务**：
   ```cmd
   python scripts/run_server.py
   ```
   浏览器访问：<http://localhost:8000/> 或 <http://localhost:8000/docs>。

---

## 方式二：仅用 Pip（不用 Conda）

1. **安装 Python 3.9–3.12**  
   从 [python.org](https://www.python.org/downloads/) 安装，安装时勾选 “Add Python to PATH”。

2. **打开命令提示符或 PowerShell**，进入项目目录后创建虚拟环境（推荐）：
   ```cmd
   cd 你的项目路径\Medical_Images
   python -m venv venv
   venv\Scripts\activate
   ```

3. **先安装 PyTorch（按需选 CPU 或 CUDA）**  
   - CPU：  
     ```cmd
     pip install torch torchvision
     ```
   - GPU（到 [pytorch.org](https://pytorch.org) 选 Windows + Pip + 你的 CUDA 版本后复制命令，例如）：
     ```cmd
     pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
     ```

4. **再安装其余依赖**：
   ```cmd
   pip install -r requirements.txt
   ```

5. **启动服务**：
   ```cmd
   python scripts/run_server.py
   ```

---

## 关于 Kaggle 笔记本与 TPU

- 本仓库中的 `kaggle_train_tpu.ipynb` 是为 **Kaggle 上开启 TPU** 设计的，依赖 `torch_xla`。
- **在 Windows 本地** 不需要安装 `torch_xla`，笔记本会自动使用 CPU 或本机 CUDA GPU；若在本地运行该笔记本，只需安装 `requirements.txt` 中的依赖（或使用 `environment.yml` 环境）即可。
- 在 Kaggle 上使用时，在 Notebook 设置里将 Accelerator 选为 TPU，并在代码中按说明安装 `albumentations`（及 Kaggle 已提供的 PyTorch/XLA 环境）即可。

---

## 常见问题

| 问题 | 处理 |
|------|------|
| `opencv` 在 conda 下报错 | 在已激活环境中执行：`pip install opencv-python-headless` |
| PyTorch 找不到 CUDA | 确认已安装对应版本 NVIDIA 驱动与 CUDA，并用官网命令重装 PyTorch（选 CUDA 版本） |
| 端口 8000 被占用 | 在 `scripts/run_server.py` 或启动命令中修改端口（如 `--port 8080`），或关闭占用该端口的程序 |
| 路径含中文或空格 | 建议将项目放在英文、无空格路径下，避免部分库报错 |

---

## 环境与脚本说明

| 文件 | 用途 |
|------|------|
| `environment.yml` | Conda 环境定义，Windows/macOS/Linux 均可使用 `conda env create -f environment.yml` |
| `requirements.txt` | Pip 依赖列表，可与 venv 或 conda 环境配合使用；Windows 上建议先按上面步骤安装 PyTorch 再执行 `pip install -r requirements.txt` |
| `setup_and_run.bat` | **Windows**：按顺序检测 conda → 检测 NVIDIA（可选）→ 用 environment.yml 安装环境 → 启动 `python scripts/run_server.py` |
| `setup_and_run.sh` | **macOS/Linux**：同上流程，在项目根目录执行 `bash setup_and_run.sh` |

按上述任一种方式完成环境搭建后，即可在 Windows 上运行训练脚本、启动 API 与前端。
