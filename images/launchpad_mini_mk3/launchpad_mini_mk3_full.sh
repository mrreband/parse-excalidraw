node ../../render-excalidraw/render.mjs --theme=dark launchpad_mini_mk3_full.excalidraw launchpad_mini_mk3_full_dark.png
node ../../render-excalidraw/render.mjs --theme=light launchpad_mini_mk3_full.excalidraw launchpad_mini_mk3_full_light.png

python ../../parse-excalidraw/parse_excalidraw_pngs.py launchpad_mini_mk3_full.excalidraw launchpad_mini_mk3_full_dark.png
python ../../parse-excalidraw/parse_excalidraw_pngs.py launchpad_mini_mk3_full.excalidraw launchpad_mini_mk3_full_light.png
