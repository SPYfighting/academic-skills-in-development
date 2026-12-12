import matplotlib.pyplot as plt


def make_figure():
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot([0, 1, 2, 3], [0, 1, 0.5, 1.5], linewidth=1.5, marker="o")
    ax.set_title("Synthetic export example")
    ax.set_xlabel("Time (a.u.)")
    ax.set_ylabel("Response (a.u.)")
    ax.grid(alpha=0.25)
    return fig
