"""统一生成 exp0~exp4 曲线、实验对比图和汇总表。"""

import argparse

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:
    from .common import EXPERIMENT_CONFIGS, RESULTS_DIR
except ImportError:
    from common import EXPERIMENT_CONFIGS, RESULTS_DIR


REQUIRED_COLUMNS = [
    "epoch",
    "train_loss",
    "train_acc",
    "val_loss",
    "val_acc",
]
OUTPUT_DPI = 300


def parse_args():
    parser = argparse.ArgumentParser(
        description="生成 Flowers102 实验曲线与对比图"
    )
    parser.add_argument(
        "--experiments",
        nargs="+",
        default=["exp0", "exp1", "exp2", "exp3", "exp4"],
        help="需要处理的实验组",
    )
    return parser.parse_args()


def set_chinese_font():
    """设置中文字体并避免负号显示异常。"""
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def load_training_log(csv_path):
    """读取并检查训练日志列。"""
    df = pd.read_csv(csv_path)
    missing_columns = [
        column for column in REQUIRED_COLUMNS if column not in df.columns
    ]
    if missing_columns:
        raise ValueError(f"{csv_path} 缺少必要列: {missing_columns}")
    return df.sort_values("epoch").reset_index(drop=True)


def save_figure(fig, output_path):
    """以报告质量保存图片并关闭画布。"""
    fig.tight_layout()
    fig.savefig(output_path, dpi=OUTPUT_DPI, bbox_inches="tight")
    plt.close(fig)


def plot_loss_curve(df, exp_name, output_path):
    """绘制训练损失和验证损失折线图。"""
    fig, ax = plt.subplots(figsize=(8, 5))

    ax.plot(
        df["epoch"],
        df["train_loss"],
        marker="o",
        linewidth=2,
        label="训练损失",
    )
    ax.plot(
        df["epoch"],
        df["val_loss"],
        marker="s",
        linewidth=2,
        label="验证损失",
    )

    ax.set_title(f"{exp_name.upper()} 训练损失与验证损失曲线", fontsize=14)
    ax.set_xlabel("训练轮次 (Epoch)", fontsize=12)
    ax.set_ylabel("损失值 (Loss)", fontsize=12)
    ax.set_xticks(df["epoch"])
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    save_figure(fig, output_path)


def plot_accuracy_curve(df, exp_name, output_path):
    """绘制准确率曲线并标出最佳验证准确率。"""
    train_acc = df["train_acc"] * 100
    val_acc = df["val_acc"] * 100

    best_index = df["val_acc"].idxmax()
    best_epoch = int(df.loc[best_index, "epoch"])
    best_val_acc = val_acc.loc[best_index]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(
        df["epoch"],
        train_acc,
        marker="o",
        linewidth=2,
        label="训练准确率",
    )
    ax.plot(
        df["epoch"],
        val_acc,
        marker="s",
        linewidth=2,
        label="验证准确率",
    )
    ax.scatter(
        best_epoch,
        best_val_acc,
        color="red",
        s=70,
        zorder=5,
        label=f"最佳验证准确率 ({best_val_acc:.2f}%)",
    )
    ax.annotate(
        f"Epoch {best_epoch}: {best_val_acc:.2f}%",
        xy=(best_epoch, best_val_acc),
        xytext=(0, -42),
        textcoords="offset points",
        ha="center",
        arrowprops={"arrowstyle": "->", "color": "red", "lw": 1.2},
        bbox={
            "boxstyle": "round,pad=0.3",
            "facecolor": "white",
            "edgecolor": "red",
            "alpha": 0.9,
        },
    )

    ax.set_title(f"{exp_name.upper()} 训练准确率与验证准确率曲线", fontsize=14)
    ax.set_xlabel("训练轮次 (Epoch)", fontsize=12)
    ax.set_ylabel("准确率 (%)", fontsize=12)
    ax.set_xticks(df["epoch"])
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    save_figure(fig, output_path)
    return best_epoch, best_val_acc


def collect_summary(experiments, results_dir):
    """读取日志与评估结果，汇总每组实验指标。"""
    summary_rows = []

    for exp_name in experiments:
        exp_dir = results_dir / exp_name
        log_path = exp_dir / "train.csv"
        metrics_path = exp_dir / "classes.csv"
        error_path = exp_dir / "errors.csv"

        if not log_path.is_file():
            print(f"跳过 {exp_name}: 缺少 {log_path}")
            continue

        log_df = load_training_log(log_path)
        best_index = log_df["val_acc"].idxmax()
        best_row = log_df.loc[best_index]

        metrics_df = pd.read_csv(metrics_path)
        error_df = pd.read_csv(error_path)
        total_samples = int(metrics_df["support"].sum())
        error_count = len(error_df)
        test_acc = (total_samples - error_count) / total_samples * 100
        macro_f1 = metrics_df["f1_score"].mean() * 100

        config = EXPERIMENT_CONFIGS.get(exp_name, {})
        summary_rows.append(
            {
                "experiment": exp_name,
                "mode": config.get("mode", ""),
                "seed": config.get("seed", ""),
                "epochs": len(log_df),
                "best_epoch": int(best_row["epoch"]),
                "best_val_acc": round(float(best_row["val_acc"]) * 100, 2),
                "test_acc": round(test_acc, 2),
                "macro_f1": round(macro_f1, 2),
                "errors": error_count,
                "total_time_sec": round(
                    float(log_df["elapsed_sec"].sum()),
                    2,
                ),
            }
        )

    return pd.DataFrame(summary_rows)


def plot_validation_comparison(experiments, results_dir, output_path):
    """将各实验验证准确率曲线画在同一张图中。"""
    colors = {
        "exp0": "#8C8C8C",
        "exp1": "#4E79A7",
        "exp2": "#2E7D32",
        "exp3": "#F28E2B",
        "exp4": "#66BB6A",
    }
    markers = {
        "exp0": "P",
        "exp1": "o",
        "exp2": "s",
        "exp3": "^",
        "exp4": "D",
    }

    fig, ax = plt.subplots(figsize=(9, 5.5))
    for exp_name in experiments:
        log_path = results_dir / exp_name / "train.csv"
        if not log_path.is_file():
            continue

        df = load_training_log(log_path)
        config = EXPERIMENT_CONFIGS.get(exp_name, {})
        label = (
            f"{exp_name} "
            f"({config.get('mode', '')}, seed={config.get('seed', '')})"
        )
        ax.plot(
            df["epoch"],
            df["val_acc"] * 100,
            color=colors.get(exp_name),
            marker=markers.get(exp_name, "o"),
            linewidth=2,
            label=label,
        )

    title_range = (
        f"{experiments[0]}–{experiments[-1]}"
        if experiments
        else "各实验"
    )
    ax.set_title(f"{title_range} 验证集准确率对比", fontsize=14)
    ax.set_xlabel("训练轮次 (Epoch)", fontsize=12)
    ax.set_ylabel("验证准确率 (%)", fontsize=12)
    ax.legend(fontsize=9)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    save_figure(fig, output_path)


def plot_metric_comparison(summary_df, output_path):
    """绘制验证准确率、测试准确率和 Macro-F1 分组柱状图。"""
    experiments = summary_df["experiment"].tolist()
    x = np.arange(len(experiments))
    width = 0.25

    fig, ax = plt.subplots(figsize=(max(9, len(experiments) * 2), 5.5))
    bars1 = ax.bar(
        x - width,
        summary_df["best_val_acc"],
        width,
        label="最佳验证准确率",
        color="#7FB3D5",
    )
    bars2 = ax.bar(
        x,
        summary_df["test_acc"],
        width,
        label="测试集准确率",
        color="#4F8A5B",
    )
    bars3 = ax.bar(
        x + width,
        summary_df["macro_f1"],
        width,
        label="Macro-F1",
        color="#A8D5A2",
    )

    for bars in (bars1, bars2, bars3):
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    title_range = (
        f"{experiments[0]}–{experiments[-1]}"
        if experiments
        else "各实验"
    )
    ax.set_title(f"{title_range} 实验结果对比", fontsize=14, pad=36)
    ax.set_xlabel("实验组", fontsize=12)
    ax.set_ylabel("百分比 (%)", fontsize=12)
    ax.set_xticks(x)
    ax.set_xticklabels(experiments)
    ax.set_ylim(0, 105)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=3,
        frameon=False,
        fontsize=9,
    )
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    save_figure(fig, output_path)


def collect_all_experiments_summary(experiments, results_dir):
    """读取 exp0~exp4 与 ensemble 的统一指标。"""
    rows = []

    for exp_name in experiments:
        metrics_path = results_dir / exp_name / "metrics.csv"
        if not metrics_path.is_file():
            print(f"跳过统一汇总中的 {exp_name}: 缺少 {metrics_path}")
            continue

        row = pd.read_csv(metrics_path).iloc[0].to_dict()
        config = EXPERIMENT_CONFIGS.get(exp_name, {})
        row["mode"] = config.get("mode", "")
        row["seed"] = config.get("seed", "")
        rows.append(row)

    ensemble_path = results_dir / "ensemble" / "summary.csv"
    if ensemble_path.is_file():
        ensemble_df = pd.read_csv(ensemble_path)
        ensemble_rows = ensemble_df[ensemble_df["model"] == "ensemble"]
        if not ensemble_rows.empty:
            row = ensemble_rows.iloc[0].to_dict()
            row["mode"] = "ensemble"
            row["seed"] = "exp2+exp4"
            rows.append(row)

    columns = [
        "model",
        "mode",
        "seed",
        "accuracy",
        "macro_precision",
        "macro_recall",
        "macro_f1",
        "top3_accuracy",
        "errors",
        "test_loss",
    ]
    if not rows:
        return pd.DataFrame(columns=columns)

    summary_df = pd.DataFrame(rows)
    for column in [
        "accuracy",
        "macro_precision",
        "macro_recall",
        "macro_f1",
        "top3_accuracy",
    ]:
        summary_df[column] = summary_df[column].astype(float).round(2)
    summary_df["errors"] = summary_df["errors"].astype(int)
    if "test_loss" in summary_df.columns:
        summary_df["test_loss"] = (
            pd.to_numeric(summary_df["test_loss"], errors="coerce").round(4)
        )
    else:
        summary_df["test_loss"] = np.nan
    return summary_df[columns]


def plot_all_experiments_comparison(summary_df, output_path):
    """绘制 exp0~exp4 与 ensemble 的综合指标总对比图。"""
    models = summary_df["model"].tolist()
    labels = [
        "exp2 + exp4 集成" if model == "ensemble" else model
        for model in models
    ]
    x = np.arange(len(models))
    width = 0.16

    metrics = [
        ("accuracy", "准确率", "#4E79A7"),
        ("macro_precision", "Macro Precision", "#F28E2B"),
        ("macro_recall", "Macro Recall", "#E15759"),
        ("macro_f1", "Macro-F1", "#76B7B2"),
        ("top3_accuracy", "Top3 准确率", "#59A14F"),
    ]

    fig, ax = plt.subplots(figsize=(max(12.5, len(models) * 2.2), 6))
    all_bars = []
    for index, (column, label, color) in enumerate(metrics):
        offset = (index - 2) * width
        bars = ax.bar(
            x + offset,
            summary_df[column],
            width,
            label=label,
            color=color,
        )
        all_bars.append(bars)

    for bars in all_bars:
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 2),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=6.5,
            )

    ax.set_title(
        f"{len(models)} 组模型综合指标对比",
        fontsize=14,
        pad=36,
    )
    ax.set_xlabel("模型", fontsize=12)
    ax.set_ylabel("百分比 (%)", fontsize=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 105)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=5,
        frameon=False,
        fontsize=8.5,
    )
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    save_figure(fig, output_path)


def collect_top_confusions(error_path, top_n=10):
    """统计集成模型最常见的真实类别与预测类别组合。"""
    error_df = pd.read_csv(error_path)
    required_columns = {"true_name", "predicted_name"}
    missing_columns = required_columns - set(error_df.columns)
    if missing_columns:
        raise ValueError(f"{error_path} 缺少必要列: {sorted(missing_columns)}")

    confusion_df = (
        error_df.groupby(["true_name", "predicted_name"])
        .size()
        .reset_index(name="count")
        .sort_values(
            ["count", "true_name", "predicted_name"],
            ascending=[False, True, True],
        )
        .head(top_n)
        .reset_index(drop=True)
    )
    return confusion_df


def plot_top_confusions(confusion_df, output_path):
    """绘制最常见的混淆类别对。"""
    labels = [
        f"{row.true_name} → {row.predicted_name}"
        for row in confusion_df.itertuples(index=False)
    ]
    counts = confusion_df["count"].to_numpy()
    positions = np.arange(len(confusion_df))

    fig, ax = plt.subplots(
        figsize=(9.5, max(4.8, len(confusion_df) * 0.46 + 1.5))
    )
    bars = ax.barh(
        positions,
        counts,
        color="#C97761",
        height=0.66,
    )
    ax.set_yticks(positions, labels)
    ax.invert_yaxis()

    max_count = int(counts.max()) if len(counts) else 1
    for bar, value in zip(bars, counts):
        ax.text(
            bar.get_width() + max_count * 0.025,
            bar.get_y() + bar.get_height() / 2,
            str(int(value)),
            va="center",
            fontsize=9,
        )

    ax.set_title("集成模型 Top 10 易混淆类别对", fontsize=14)
    ax.set_xlabel("误分类次数", fontsize=12)
    ax.set_xlim(0, max_count + max(0.5, max_count * 0.12))
    ax.set_xticks(range(0, max_count + 1))
    ax.grid(True, axis="x", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    save_figure(fig, output_path)


def collect_weak_classes(classes_path, bottom_n=10):
    """读取逐类别指标并选出 F1 最低的类别。"""
    class_df = pd.read_csv(classes_path)
    required_columns = {
        "class_name",
        "precision",
        "recall",
        "f1_score",
        "support",
    }
    missing_columns = required_columns - set(class_df.columns)
    if missing_columns:
        raise ValueError(f"{classes_path} 缺少必要列: {sorted(missing_columns)}")

    for column in ("precision", "recall", "f1_score"):
        values = pd.to_numeric(class_df[column], errors="raise")
        class_df[column] = values * 100 if values.max() <= 1.01 else values

    class_df["support"] = pd.to_numeric(
        class_df["support"],
        errors="raise",
    ).astype(int)
    weak_df = class_df.sort_values(
        ["f1_score", "recall", "class_name"],
        ascending=[True, True, True],
    ).head(bottom_n)
    return weak_df.rename(
        columns={
            "precision": "precision_percent",
            "recall": "recall_percent",
            "f1_score": "f1_percent",
        }
    )[
        [
            "class_name",
            "support",
            "f1_percent",
            "precision_percent",
            "recall_percent",
        ]
    ].reset_index(drop=True)


def plot_weak_classes(weak_df, output_path):
    """绘制 F1 最低类别的水平柱状图。"""
    labels = [
        f"{row.class_name} (n={int(row.support)})"
        for row in weak_df.itertuples(index=False)
    ]
    scores = weak_df["f1_percent"].to_numpy()
    positions = np.arange(len(weak_df))

    fig, ax = plt.subplots(
        figsize=(9.5, max(4.8, len(weak_df) * 0.46 + 1.5))
    )
    bars = ax.barh(
        positions,
        scores,
        color="#6A8FA8",
        height=0.66,
    )
    ax.set_yticks(positions, labels)
    ax.invert_yaxis()

    for bar, value in zip(bars, scores):
        ax.text(
            bar.get_width() + 0.8,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.2f}%",
            va="center",
            fontsize=9,
        )

    ax.set_title("集成模型 F1 最低的 10 个类别", fontsize=14)
    ax.set_xlabel("F1 分数 (%)", fontsize=12)
    ax.set_xlim(0, 105)
    ax.grid(True, axis="x", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    save_figure(fig, output_path)


def main():
    args = parse_args()
    set_chinese_font()

    summary_df = collect_summary(args.experiments, RESULTS_DIR)
    if summary_df.empty:
        raise RuntimeError("没有找到可绘制的实验数据")

    for exp_name in summary_df["experiment"]:
        exp_dir = RESULTS_DIR / exp_name
        log_df = load_training_log(exp_dir / "train.csv")

        loss_path = exp_dir / "loss.png"
        acc_path = exp_dir / "acc.png"
        plot_loss_curve(log_df, exp_name, loss_path)
        best_epoch, best_val_acc = plot_accuracy_curve(
            log_df,
            exp_name,
            acc_path,
        )
        print(
            f"{exp_name}: loss.png、acc.png 已生成，"
            f"最佳验证准确率 Epoch {best_epoch} = {best_val_acc:.2f}%"
        )

    summary_dir = RESULTS_DIR / "summary"
    summary_dir.mkdir(parents=True, exist_ok=True)

    validation_compare_path = summary_dir / "val_acc.png"
    metric_compare_path = summary_dir / "exp_metrics.png"
    summary_path = summary_dir / "exp_summary.csv"

    plot_validation_comparison(
        summary_df["experiment"].tolist(),
        RESULTS_DIR,
        validation_compare_path,
    )
    plot_metric_comparison(summary_df, metric_compare_path)
    summary_df.to_csv(summary_path, index=False, encoding="utf-8-sig")

    all_summary_df = collect_all_experiments_summary(
        args.experiments,
        RESULTS_DIR,
    )
    if not all_summary_df.empty:
        all_summary_path = summary_dir / "all_summary.csv"
        all_compare_path = summary_dir / "all_metrics.png"
        all_summary_df.to_csv(
            all_summary_path,
            index=False,
            encoding="utf-8-sig",
        )
        plot_all_experiments_comparison(
            all_summary_df,
            all_compare_path,
        )
        print(f"全部模型汇总表: {all_summary_path}")
        print(f"全部模型对比图: {all_compare_path}")

    ensemble_dir = RESULTS_DIR / "ensemble"
    ensemble_error_path = ensemble_dir / "errors.csv"
    ensemble_classes_path = ensemble_dir / "classes.csv"
    if ensemble_error_path.is_file() and ensemble_classes_path.is_file():
        confusion_df = collect_top_confusions(ensemble_error_path)
        weak_df = collect_weak_classes(ensemble_classes_path)

        confusion_csv_path = summary_dir / "confusions.csv"
        confusion_plot_path = summary_dir / "confusions.png"
        weak_csv_path = summary_dir / "weak_classes.csv"
        weak_plot_path = summary_dir / "weak_classes.png"

        confusion_df.to_csv(
            confusion_csv_path,
            index=False,
            encoding="utf-8-sig",
        )
        weak_df.round(2).to_csv(
            weak_csv_path,
            index=False,
            encoding="utf-8-sig",
        )
        plot_top_confusions(confusion_df, confusion_plot_path)
        plot_weak_classes(weak_df, weak_plot_path)

        print(f"易混淆类别表: {confusion_csv_path}")
        print(f"易混淆类别图: {confusion_plot_path}")
        print(f"低 F1 类别表: {weak_csv_path}")
        print(f"低 F1 类别图: {weak_plot_path}")

    print(f"验证准确率对比图: {validation_compare_path}")
    print(f"综合指标对比图: {metric_compare_path}")
    print(f"实验汇总表: {summary_path}")


if __name__ == "__main__":
    main()
