import matplotlib.pyplot as plt
from matplotlib import cm
import pandas as pd

PLAYERS_AS_LINES = False
BOSS_COLOUR = 'red'

DATES = ["18-09-2025"]
FIGHT_IDS = [20]
EVENT_SETS = [4, 5]
SELECTED_PLAYERS = ["Yejla", "Xeqtioner"]

if __name__ == "__main__":
    df = pd.read_csv("nks_avg_positions.csv")
    df = df.drop('timestamp', axis=1)

    """
    beam_set: 1-3
    1: 00:12-00:17
    2: 00:52-00:56
    3: 01:31-01:37
    """
    #df = df[df['event_set'].isin(EVENT_SETS)]
    #df = df[df['date'].isin(DATES)]
    #df = df[df['fight'].isin(FIGHT_IDS)]

    boss_df = df[df['actor'] == "Dimensius"]
    player_df = df[df['actor'] != "Dimensius"]

    #player_df = player_df[player_df['actor'].isin(SELECTED_PLAYERS)]

    unique_actors = player_df['actor'].unique()

    cmap = cm.get_cmap('tab20', len(unique_actors))

    fig, ax = plt.subplots()

    if PLAYERS_AS_LINES:
        for i, (actor, group) in enumerate(player_df.groupby("actor")):
            ax.plot(group["y"], group["x"], color=cmap(i), label=actor, linewidth=2)
    else:
        for i, (actor, group) in enumerate(player_df.groupby("actor")):
            ax.scatter(group["y"], group["x"], color=cmap(i), label=actor)

    if not boss_df.empty:
        ax.scatter(boss_df["y"], boss_df["x"], color=BOSS_COLOUR, label="Dimensius", s=50)

    ax.legend(title="Actor")
    ax.set_aspect('equal')
    ax.invert_xaxis()

    plt.show()
