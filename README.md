[![make.fun · Tiny Robot Coffee Buddy Art Jam](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/Agus12341/tiny-robot-coffee-buddy/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/Agus12341/tiny-robot-coffee-buddy/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

# Tiny Robot Coffee Buddy

One square picture of a tiny robot buddy holding a cup of coffee, drawn
entirely in code for the make.fun bounty [Tiny Robot Coffee Buddy Art
Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f).

`main.py` draws the picture with PIL vector-style shapes on a warm cafe
palette: a big-headed little robot with glossy eyes, rosy cheeks and a
mustard scarf, hugging a coral mug of coffee with heart latte art and
three curls of steam, standing on a rug with a few coffee beans nearby.
The scene is rendered at 4x size and downscaled, so the silhouette and
edges stay clean at game-icon size. The rendered picture sits beside the
program as `entry.png` (1024 by 1024, inside the 1 MiB gate).

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

`main.py` writes the picture to `$MAKEFUN_OUTPUT_DIR/entry.png`, or to
`/output/entry.png` when the variable is not set, as in the grader.
Needs Python 3 and Pillow.
