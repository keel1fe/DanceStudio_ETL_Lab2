from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def create_chart(valid_count, rejected_count, output="reports/etl_result.png"):
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    labels = ["Загружено", "Отклонено"]
    values = [valid_count, rejected_count]
    bars = ax.bar(labels, values)
    ax.set_title("Результаты ETL-обработки тренеров")
    ax.set_ylabel("Количество записей")
    ax.set_ylim(0, max(values + [1]) + 1)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, value + 0.05, str(value), ha="center")
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)
