# Flowers102 花卉图像识别系统

基于 PyTorch、ResNet18 迁移学习和 Flowers102 数据集的 102 类花卉图像分类系统。项目包含数据过滤与划分、随机初始化基线、四组迁移学习对照实验、测试集评估、错误样本导出、混淆矩阵、Grad-CAM 可解释性分析，以及 Flask 后端和原生前端页面。

## 功能概览

- 使用固定随机种子完成 Flowers102 的分层 `train / val / test` 划分
- 过滤灰度图和小于 32 像素的图片
- 训练集强增强，验证集与测试集采用弱增强和 ImageNet 归一化
- ResNet18 支持 `full` 从头训练、冻结主干和解冻 `layer4` 三种训练模式
- 基线 `exp0` 与四组对照实验 `exp1`～`exp4`，支持早停和 CSV 训练日志
- exp2 + exp4 双模型概率集成作为最终部署改进
- 输出整体准确率、逐类别精确率/召回率/F1、错误样本和混淆矩阵
- 原生梯度实现 Grad-CAM，输出正确样本和主体聚焦的混淆错误样本
- Flask 提供 `POST /predict` 推理接口
- 单文件前端支持拖拽上传、粘贴图片、示例体验、批量识别和 Top3 概率展示
- 提供 Flowers102 全部 102 类中英文名称与花种扩展资料
- 前端内置带缩略图的 102 类花卉图鉴，支持中文、英文和拉丁学名搜索
- 支持将单张识别结果导出为包含图片、Top3 和花种资料的 PNG 卡片

## 项目结构

```text
flower_cls/
├── code/
│   ├── __init__.py
│   ├── common.py              # 公共配置、随机种子、设备与 ResNet18 加载
│   ├── dataset.py             # 数据过滤、划分、增强、类别统计与 DataLoader
│   ├── train.py               # 训练、早停、CSV 日志与最优权重保存
│   ├── eval.py                # 测试集评估、逐类指标、错误样本与混淆矩阵
│   ├── metrics.py             # 评估指标、错误样本和混淆矩阵公共函数
│   ├── ensemble.py            # exp2+exp4 概率集成评估与对比
│   ├── gradcam.py             # 原生 Grad-CAM 可视化
│   └── plots.py               # 实验曲线、对比图与汇总表
├── data/
│   └── flowers-102/           # Flowers102 原始 jpg 图片与标签文件
├── save_model/
│   ├── exp0/best.pth
│   ├── exp1/best.pth
│   ├── exp2/best.pth
│   ├── exp3/best.pth
│   └── exp4/best.pth
├── results/
│   ├── exp0/ ~ exp4/          # 日志、指标、曲线、错误样本、混淆矩阵
│   ├── ensemble/              # 集成汇总、对比图、错误样本、混淆矩阵、Grad-CAM
│   └── summary/
│       ├── exp_summary.csv    # exp0～exp4 指标汇总表
│       ├── exp_metrics.png    # exp0～exp4 指标对比图
│       ├── val_acc.png        # exp0～exp4 验证准确率对比图
│       ├── all_summary.csv    # 五个实验与集成的统一汇总表
│       ├── all_metrics.png    # 五个实验与集成的综合对比图
│       ├── confusions.csv     # 集成模型 Top 10 易混淆类别对
│       ├── confusions.png     # 易混淆类别对柱状图
│       ├── weak_classes.csv   # 集成模型 F1 最低的 10 个类别
│       └── weak_classes.png   # 低 F1 类别柱状图
├── web/
│   ├── app.py                 # Flask 推理后端，端口 5000
│   ├── class_map.py           # Flowers102 完整中英文类别映射
│   ├── flower_info.py         # 102 类花卉的学名、生长状态和习性资料
│   ├── static/atlas/          # 102 类花卉图鉴缩略图
│   ├── static/samples/        # 前端一键体验示例图片
│   ├── bg.jpg                 # 前端页面背景图
│   └── index.html             # 单文件前端页面
├── requirements.txt
└── README.md
```

建议将 `flower_cls` 目录作为公开代码仓库的根目录上传。

## 环境说明

- Python 3.10 及以上
- PyTorch 与 torchvision
- Flask、NumPy、SciPy、scikit-learn、Pillow
- matplotlib、seaborn、pandas、opencv-python、tqdm
- 推荐使用支持 CUDA 的 GPU 训练；无 CUDA 时自动使用 CPU

当前实测环境：

- Python 3.10.22
- PyTorch 2.11.0+cu128、torchvision 0.26.0+cu128
- CUDA 12.8，可用 GPU
- Flask 3.1.3、scikit-learn 1.7.2
- pandas 2.3.3、matplotlib 3.10.9、OpenCV 5.1.0

### 安装依赖

在 `flower_cls` 根目录执行：

```powershell
cd flower_cls
python -m pip install -r requirements.txt
```

如需 GPU 训练，请先根据本机 CUDA 版本安装对应的 PyTorch 和 torchvision，再安装其他依赖。

## 模型权重

模型权重不直接存放在普通 Git 仓库中，请从 GitHub Releases 下载：

```text
https://github.com/Duanwenying/flower_cls/releases/tag/v1.0.0
```

下载 `flower_models.zip` 后，在 `flower_cls` 根目录执行：

```powershell
Expand-Archive -Path .\flower_models.zip -DestinationPath . -Force
```

解压后应得到：

```text
save_model/
├── exp0/best.pth
├── exp1/best.pth
├── exp2/best.pth
├── exp3/best.pth
└── exp4/best.pth
```

文件内容可通过同页的 `SHA256SUMS.txt` 核对。Flask 离线推理需要 `exp2` 和 `exp4` 两组权重，其余三组用于复现实验和评估结果。

## 数据准备

项目使用 Oxford 102 Flowers 数据集，共 102 个类别、8,189 张图片。数据目录应保持为：

- 数据集页面：`https://www.robots.ox.ac.uk/~vgg/data/flowers/102/`
- 图片压缩包：`https://www.robots.ox.ac.uk/~vgg/data/flowers/102/102flowers.tgz`

```text
data/
└── flowers-102/
    ├── jpg/
    ├── imagelabels.mat
    ├── setid.mat
    └── 102flowers.tgz
```

将官方压缩包放到 `data/flowers-102/` 后解压：

```powershell
cd flower_cls
tar -xzf data\flowers-102\102flowers.tgz -C data\flowers-102
```

检查数据过滤、划分和类别统计：

```powershell
python -m code.dataset
```

数据模块会：

- 读取 `imagelabels.mat` 与 `jpg/image_XXXXX.jpg`
- 过滤灰度图、小于 32 像素的图片和无法读取的图片
- 使用固定种子 42 按 `70% / 15% / 15%` 分层划分 train、val、test
- 打印每一类在三个划分中的样本数量
- 返回训练集、验证集和测试集 DataLoader

当前完整数据划分结果为：

| 划分 | 样本数 |
| --- | ---: |
| 训练集 | 5732 |
| 验证集 | 1228 |
| 测试集 | 1229 |

## 图像预处理

- 训练集：`RandomResizedCrop(224)`、随机水平翻转、旋转 15 度、颜色扰动
- 验证集/测试集：`Resize(256)`、`CenterCrop(224)`
- 张量转换与 ImageNet 标准化
- ImageNet 均值：`[0.485, 0.456, 0.406]`
- ImageNet 标准差：`[0.229, 0.224, 0.225]`

推理最终输入尺寸为 `3 × 224 × 224`。

## 基线对照与四组迁移学习实验

`exp0` 为随机初始化基线，`exp1～exp4` 采用“冻结策略 × 随机种子”的 2×2 设计：

| 实验 | 训练模式 | 训练随机种子 | 说明 |
| --- | --- | ---: | --- |
| exp0 | full | 42 | 随机初始化，从头训练，不使用迁移学习 |
| exp1 | freeze | 42 | 冻结主干，仅训练分类头 |
| exp2 | layer4 | 42 | 解冻 layer4 和分类头进行微调 |
| exp3 | freeze | 2025 | 冻结主干的第二组随机种子实验 |
| exp4 | layer4 | 2025 | 解冻 layer4 的第二组随机种子实验 |

学习率设置：

- 分类头：`1e-3`
- 主干 / layer4 微调：`1e-4`

### 训练命令

```powershell
cd flower_cls

python -m code.train --exp exp0 --epochs 10 --patience 4 --batch-size 32 --num-workers 4
python -m code.train --exp exp1 --epochs 10 --patience 4 --batch-size 32 --num-workers 4
python -m code.train --exp exp2 --epochs 10 --patience 4 --batch-size 32 --num-workers 4
python -m code.train --exp exp3 --epochs 10 --patience 4 --batch-size 32 --num-workers 4
python -m code.train --exp exp4 --epochs 10 --patience 4 --batch-size 32 --num-workers 4
```

如果显存不足，可将 `--batch-size` 调小。CPU 环境可将 `--num-workers` 设置为 0。

### 训练输出

- `save_model/<exp>/best.pth`：验证集表现最优的模型权重
- `results/<exp>/train.csv`：每轮训练损失、验证损失、训练准确率和验证准确率

## 测试集评估

```powershell
python -m code.eval --exp exp0 --batch-size 32 --num-workers 4
python -m code.eval --exp exp1 --batch-size 32 --num-workers 4
python -m code.eval --exp exp2 --batch-size 32 --num-workers 4
python -m code.eval --exp exp3 --batch-size 32 --num-workers 4
python -m code.eval --exp exp4 --batch-size 32 --num-workers 4
```

评估输出：

- `results/<exp>/metrics.csv`：准确率、Macro Precision、Macro Recall、Macro-F1、Top3 准确率、错误数和测试集 loss
- `results/<exp>/classes.csv`：每一类的精确率、召回率、F1 和样本数
- `results/<exp>/errors.csv`：误分类样本路径、真实标签、预测标签和置信度
- `results/<exp>/matrix.png`：102 类混淆矩阵

### 当前实验结果

| 实验 | 最优 Epoch | 验证集最优准确率 | 测试集准确率 | Macro-F1 |
| --- | ---: | ---: | ---: | ---: |
| exp0 | 10 | 58.88% | 57.85% | 53.96% |
| exp1 | 9 | 87.30% | 88.45% | 87.91% |
| exp2 | 9 | 96.50% | 96.66% | 96.45% |
| exp3 | 10 | 88.27% | 88.45% | 87.30% |
| exp4 | 9 | 96.91% | 96.58% | 96.27% |

结论：随机初始化的 exp0 测试准确率为 57.85%；使用 ImageNet 预训练特征后，冻结主干达到 88.45%，解冻 `layer4` 进一步提升到 96.58%～96.66%，说明迁移学习和高层语义微调均带来了明显收益。

exp4 是验证集准确率最高的单模型（96.91%）；最终部署采用 exp2 + exp4 概率集成。

需要区分验证集与测试集：exp2 的测试准确率 96.66%、Macro-F1 96.45% 略高于 exp4 的 96.58%、96.27%，但差距很小，不能据此在测试集上反向挑选模型；模型选择以验证集为准，exp4 作为验证集最优单模型参与集成，最终部署以集成的 97.23% 为最优结果。

运行 exp0 训练和评估后，`results/summary/` 会自动把 exp0 纳入统一对比表和验证准确率折线图。

**exp0 是基线，用来对比验证迁移学习在本花卉数据集上的性能提升效果。**

### exp2 + exp4 概率集成改进

对同一张图片分别运行 exp2 和 exp4，各自做 softmax 后对 102 类概率求平均，再按平均概率取 Top3：

```powershell
python -m code.ensemble --batch-size 64 --num-workers 4
```

集成对比结果：

| 模型 | 准确率 | Macro-F1 | Top3 准确率 | 错误数 |
| --- | ---: | ---: | ---: | ---: |
| exp2 | 96.66% | 96.45% | 98.86% | 41 |
| exp4 | 96.58% | 96.27% | 98.70% | 42 |
| exp2 + exp4 集成 | 97.23% | 96.97% | 98.86% | 34 |

输出文件：

- `results/ensemble/summary.csv`
- `results/ensemble/compare.png`
- `results/ensemble/classes.csv`
- `results/ensemble/errors.csv`
- `results/ensemble/matrix.png`

集成后错误数从 41/42 降到 34，准确率和 Macro-F1 均有提升。

### 统一生成曲线和对比图

```powershell
python -m code.plots
```

脚本会为默认实验组 exp0～exp4 分别生成：

- `results/<exp>/loss.png`
- `results/<exp>/acc.png`

并生成：

- `results/summary/val_acc.png`：exp0～exp4 验证准确率曲线对比
- `results/summary/exp_metrics.png`：最佳验证准确率、测试准确率、Macro-F1 对比
- `results/summary/exp_summary.csv`：exp0～exp4 实验指标汇总表
- `results/summary/all_metrics.png`：exp0～exp4 与 ensemble 的综合指标总对比
- `results/summary/all_summary.csv`：exp0～exp4 与 ensemble 的统一汇总表
- `results/summary/confusions.csv`：集成模型 Top 10 易混淆类别对
- `results/summary/confusions.png`：易混淆类别对柱状图
- `results/summary/weak_classes.csv`：集成模型 F1 最低的 10 个类别
- `results/summary/weak_classes.png`：低 F1 类别柱状图

所有图片均使用中文标题、坐标轴和图例，分辨率为 300 DPI，准确率曲线会标注验证集最佳点。

## Grad-CAM 可视化

默认解释最终部署的 exp2 + exp4 概率集成模型：遍历测试集，找到第一张预测正确样本，以及后续第一张“预测错误但热力仍落在花卉主体上”的样本：

```powershell
python -m code.gradcam --exp ensemble --batch-size 32 --num-workers 4
```

输出文件：

- `results/ensemble/gradcam/correct.png`
- `results/ensemble/gradcam/confused_wrong.png`

集成 Grad-CAM 会先得到集成模型的最终预测类别，再分别计算 exp2 和 exp4 对该类别的 Grad-CAM，归一化后平均，不依赖第三方解释库。

如果只需要解释单个分支，也可以运行：

```powershell
python -m code.gradcam --exp exp4
```

该命令会重新生成 `results/exp4/gradcam/`，作为单模型分支对照；当前项目默认保留的是集成 Grad-CAM 输出。

## Flask 推理后端

启动后端：

```powershell
cd flower_cls
python -m web.app
```

或：

```powershell
python web\app.py
```

服务默认监听 `0.0.0.0:5000`，提供页面、图鉴、健康检查和预测接口：

```text
GET  http://127.0.0.1:5000/
GET  http://127.0.0.1:5000/bg.jpg
GET  http://127.0.0.1:5000/health
GET  http://127.0.0.1:5000/classes
POST http://127.0.0.1:5000/predict
Content-Type: multipart/form-data
字段名：image
```

后端行为：

- `GET /` 直接返回 `web/index.html`
- `GET /bg.jpg` 返回页面背景图
- `GET /health` 返回服务状态
- `GET /classes` 返回 Flowers102 全部 102 类的名称与花种资料
- 同时加载 `save_model/exp2/best.pth` 和 `save_model/exp4/best.pth`
- 两个模型各自对 logits 做 softmax，再对概率求平均
- 使用与验证/测试完全一致的预处理
- 在平均概率中取概率最大的前 3 个类别
- 置信度乘以 100 并保留两位小数
- 返回中文和英文类别名称
- 返回 Flowers102 全部 102 类花卉的拉丁学名、生长状态和生长习性资料
- 开启 CORS，允许前端跨域访问
- 校验缺失字段、空文件、非图片和损坏图片

返回格式：

```json
{
  "main_name": "荷花",
  "main_en": "lotus",
  "scientific_name": "Nelumbo nucifera",
  "growth_status": "多年生水生草本，根状茎（藕）横生，叶盾状圆形，挺出水面，花期6-9月，花单生，大而艳丽，花色粉、白等",
  "growth_habits": "喜阳光充足、温暖的环境，耐寒性中等，适宜静水栽培，水深50-100cm，忌浑浊水和荫蔽",
  "conf": 99.93,
  "top3": [
    {"cn": "荷花", "en": "lotus", "conf": 99.93},
    {"cn": "耧斗菜", "en": "columbine", "conf": 0.04},
    {"cn": "睡莲", "en": "water lily", "conf": 0.01}
  ]
}
```

## 前端页面

后端启动后，用浏览器直接访问：

```text
http://127.0.0.1:5000/
```

也可以直接打开 `web/index.html`，页面仍会通过 CORS 请求本地预测接口。

页面支持：

- 点击选择或拖拽上传花卉图片
- 示例照片一键体验
- 支持 Ctrl+V 粘贴剪贴板图片
- 多图片批量识别：支持一次多选或多次追加，带进度条，每张卡片展示花种资料
- 图片预览与文件信息显示
- 识别与重置操作
- 主类别显示为“中文名称（英文名称）”
- Top3 类别、百分比数值和进度条展示
- 显示全部 102 类花卉的英文名、拉丁学名、生长状态和生长习性卡片
- 花卉图鉴弹窗支持按中文、英文或拉丁学名搜索，列表显示缩略图，详情显示大图和完整资料
- 单张识别完成后可将结果导出为本地 PNG 结果卡片
- 非图片、空文件、网络异常和服务端错误提示
- 最终部署说明与默认收起的 exp0～exp4 对照实验表

## 可复现性说明

`data/flowers-102/jpg/`、`data/flowers-102/*.tgz` 和 `save_model/*/*.pth` 体积较大，不应直接提交到普通 Git 仓库。建议：

- 数据集从官方链接下载，按本 README 解压
- 训练权重放入 GitHub Releases、Git LFS 或网盘，并在仓库中给出下载说明
- 代码、`requirements.txt`、结果 CSV/PNG 和本 README 纳入仓库

在公开仓库中，从数据准备、训练、评估、Grad-CAM 到 Flask 推理的完整流程均可按上述命令复现。

## 已知限制

- 当前采用固定种子的 70/15/15 自定义分层划分，与 Flowers102 官方 1020/1020/6149 划分不同，因此准确率不能直接与论文结果比较。
- 单个 ResNet18 在测试集上仍有少量错误，错误主要集中在花瓣形状或颜色相近的类别。
- 当前后端只做花卉分类，不包含非花卉拒识或置信度校准。
- 当前部署模型为 exp2 + exp4 两模型集成，后续可继续比较多随机种子或 TTA 方案。
- 花种扩展资料已覆盖 Flowers102 全部 102 类；资料用于课程展示和辅助认知，正式应用前仍建议核对专业植物学资料。
- `web/static/atlas/` 中每类一张缩略图取自 Flowers102 数据集，仅用于课程项目展示，不代表额外标注数据。
