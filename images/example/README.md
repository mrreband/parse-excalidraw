# example

[`example.excalidraw`](example.excalidraw) - sample diagram with 3+1 rectangles using the default color `#9c36b5` ![purple.png](rendered/purple.png)

![example_dark.png](rendered/example_dark.png)

[`example.sh`](example.sh) - script to render and parse:

```sh
> ./example.sh
rendering example.excalidraw (dark)...
Saved: rendered/example_dark.png
rendering example.excalidraw (light)...
Saved: rendered/example_light.png

parsing rendered/example_dark.png...
Using key_color rgb: (156, 54, 181) (hex ##9c36b5)); bg_rgb: (18, 18, 18), theme: dark
*** Found 4 box(es) with color #9c36b5 ***
    - saved parsed/launchpad_mini_mk3_full_dark.png
    - saved parsed/launchpad_mini_mk3_dark.png
    - saved parsed/modded_mini_mk3_dark.png
    - saved parsed/launchpad_mini_mk3_programmer_mode_dark.png

parsing rendered/example_light.png...
Using key_color rgb: (156, 54, 181) (hex ##9c36b5)); bg_rgb: (255, 255, 255), theme: light
*** Found 4 box(es) with color #9c36b5 ***
    - saved parsed/launchpad_mini_mk3_full_light.png
    - saved parsed/launchpad_mini_mk3_light.png
    - saved parsed/modded_mini_mk3_light.png
    - saved parsed/launchpad_mini_mk3_programmer_mode_light.png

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
  - [parsed/modded_mini_mk3_dark.png](./parsed/modded_mini_mk3_dark.png)
  - [parsed/modded_mini_mk3_light.png](./parsed/modded_mini_mk3_light.png)
  - [parsed/launchpad_mini_mk3_programmer_mode_dark.png](./parsed/launchpad_mini_mk3_programmer_mode_dark.png)
  - [parsed/launchpad_mini_mk3_programmer_mode_light.png](./parsed/launchpad_mini_mk3_programmer_mode_light.png)
- preview (step 3 output):
  - [preview.md](./preview.md)
