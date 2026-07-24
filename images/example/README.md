# example

[`example.excalidraw`](example.excalidraw) - sample diagram with 2+1 frames:

<picture><source media="(prefers-color-scheme: dark)" srcset="example_excalidraw_dark.png"><source media="(prefers-color-scheme: light)" srcset="example_excalidraw_light.png"><img alt="example" src="example_excalidraw_dark.png"></picture>

---

[`example.sh`](example.sh) - script to render and parse:

```sh
> ./example.sh
render example.excalidraw (dark)...
Saved: rendered/example_dark.png
render example.excalidraw (light)...
Saved: rendered/example_light.png

parse rendered/example_dark.png...
bg_rgb: (18, 18, 18), theme: dark
*** Found 3 frame(s) ***
    - saved parsed/launchpad_mini_mk3_dark.png
    - saved parsed/modded_mini_mk3_dark.png
    - saved parsed/launchpad_mini_mk3_full_dark.png

parse rendered/example_light.png...
bg_rgb: (255, 255, 255), theme: light
*** Found 3 frame(s) ***
    - saved parsed/launchpad_mini_mk3_light.png
    - saved parsed/modded_mini_mk3_light.png
    - saved parsed/launchpad_mini_mk3_full_light.png

make preview.md...
    - saved preview.md
```

---

## example output files:

- rendered (step 1 output):
  - [rendered/example_dark.png](./rendered/example_dark.png)
  - [rendered/example_light.png](./rendered/example_light.png)
- parsed (step 2 output):
  - [parsed/launchpad_mini_mk3_dark.png](./parsed/launchpad_mini_mk3_dark.png)
  - [parsed/launchpad_mini_mk3_light.png](./parsed/launchpad_mini_mk3_light.png)
  - [parsed/launchpad_mini_mk3_full_dark.png](./parsed/launchpad_mini_mk3_full_dark.png)
  - [parsed/launchpad_mini_mk3_full_light.png](./parsed/launchpad_mini_mk3_full_light.png)
  - [parsed/modded_mini_mk3_dark.png](./parsed/modded_mini_mk3_dark.png) (automatically named from text in the frame)
  - [parsed/modded_mini_mk3_light.png](./parsed/modded_mini_mk3_light.png) (automatically named from text in the frame)
- preview (step 3 output):
  - [preview.md](./preview.md)
