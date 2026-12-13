from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


def make_paper(output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / "paper.pdf"
    with PdfPages(pdf_path) as pdf:
        fig = plt.figure(figsize=(8, 10))
        fig.text(0.08, 0.94, "Synthetic Paper: Pathway X and Response", fontsize=16, weight="bold")
        fig.text(0.08, 0.88, "Abstract", fontsize=13, weight="bold")
        fig.text(0.08, 0.84, "We tested whether pathway X improves response.", fontsize=11)
        fig.text(0.08, 0.80, "The method uses a 2 stage calibration.", fontsize=11)
        fig.text(0.08, 0.74, "Introduction", fontsize=13, weight="bold")
        fig.text(0.08, 0.70, "The study focuses on a reproducible workflow and a fixed validation cohort.", fontsize=11)
        fig.text(0.08, 0.64, "Methods", fontsize=13, weight="bold")
        fig.text(0.08, 0.60, "Samples were processed with the same pipeline in both groups.", fontsize=11)
        pdf.savefig(fig)
        plt.close(fig)

        fig = plt.figure(figsize=(8, 10))
        fig.text(0.08, 0.94, "Results and Discussion", fontsize=16, weight="bold")
        fig.text(0.08, 0.88, "Response increased by 25 percent after 10 days.", fontsize=11)
        fig.text(0.08, 0.82, "Figure 1. Mean response by group.", fontsize=11)
        ax = fig.add_axes([0.15, 0.48, 0.70, 0.25])
        ax.bar(["Control", "Pathway X"], [1.0, 1.25], color=["#999999", "#4477AA"])
        ax.set_ylabel("Relative response")
        fig.text(0.08, 0.36, "Discussion", fontsize=13, weight="bold")
        fig.text(0.08, 0.32, "The effect was not significant in the validation cohort.", fontsize=11)
        fig.text(0.08, 0.28, "Conclusion", fontsize=13, weight="bold")
        fig.text(0.08, 0.24, "The workflow is reproducible, but confirmation is required.", fontsize=11)
        pdf.savefig(fig)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3))
    ax.bar(["Control", "Pathway X"], [1.0, 1.25], color=["#999999", "#4477AA"])
    ax.set_ylabel("Relative response")
    ax.set_title("Figure 1. Mean response by group")
    fig.tight_layout()
    fig.savefig(output_dir / "figure1.png", dpi=160)
    plt.close(fig)
    return pdf_path


if __name__ == "__main__":
    import sys
    make_paper(sys.argv[1])
