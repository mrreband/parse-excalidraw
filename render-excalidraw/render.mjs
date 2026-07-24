/**
 * Export an Excalidraw file to PNG using @excalidraw/utils.
 *
 * Usage:
 *   node render.mjs [--theme=dark|light] <file.excalidraw> <output.png>
 *
 * If --theme is omitted, the theme stored in the .excalidraw file is used.
 *
 * Note: requires jsdom + canvas npm packages to polyfill browser globals.
 * If fonts render incorrectly, register Excalidraw fonts via canvas.registerFont()
 * pointing at the woff2 files from node_modules/@excalidraw/excalidraw/dist/
 */

import canvasModule from "canvas";
import { Path2D, applyPath2DToCanvasRenderingContext } from "path2d";
const { createCanvas, Image, CanvasRenderingContext2D } = canvasModule;

// patch node-canvas context so ctx.fill(path2d) / stroke / clip work correctly
applyPath2DToCanvasRenderingContext(CanvasRenderingContext2D);
import { JSDOM } from "jsdom";
import { readFileSync, writeFileSync } from "fs";
import { argv, exit } from "process";

// Polyfill browser globals before @excalidraw/utils is imported.
// Dynamic import below ensures these are set first.
const dom = new JSDOM("<!DOCTYPE html><html><body></body></html>");
global.window = dom.window;
global.document = dom.window.document;
global.Image = Image; // node-canvas Image handles bitmap decoding
global.Blob = dom.window.Blob;
global.HTMLCanvasElement = dom.window.HTMLCanvasElement;
global.devicePixelRatio = 1;
global.location = dom.window.location;
global.Path2D = Path2D;

// stub FontFace + document.fonts so @excalidraw/utils font-loading doesn't throw
class FontFaceMock {
    constructor(family, source) { this.family = family; this.status = "loaded"; }
    load() { return Promise.resolve(this); }
}
global.FontFace = FontFaceMock;
dom.window.document.fonts = {
    add: () => {},
    delete: () => {},
    has: () => false,
    check: () => true,
    load: () => Promise.resolve([]),
    ready: Promise.resolve(),
    forEach: () => {},
    [Symbol.iterator]: function* () {},
};


const { exportToCanvas } = await import("@excalidraw/utils");

/**
 * Apply invert(93%) hue-rotate(180deg) to canvas pixel data in-place.
 * This is the CSS filter Excalidraw uses for dark mode — Cairo doesn't
 * implement it natively, so we replicate it here.
 *
 * invert(93%): c' = 0.93 - 0.86*c  (normalized 0-1)
 * hue-rotate(180deg): W3C color matrix with cos=-1, sin=0
 */
function applyDarkModeFilter(canvas) {
    const ctx = canvas.getContext("2d");
    const { width, height } = canvas;
    const imageData = ctx.getImageData(0, 0, width, height);
    const d = imageData.data; // Uint8ClampedArray, RGBA
    for (let i = 0; i < d.length; i += 4) {
        // invert(93%)
        let r = 0.93 - 0.86 * (d[i]   / 255);
        let g = 0.93 - 0.86 * (d[i+1] / 255);
        let b = 0.93 - 0.86 * (d[i+2] / 255);
        // hue-rotate(180deg)
        d[i]   = Math.max(0, Math.min(255, (-0.574*r + 1.430*g + 0.144*b) * 255));
        d[i+1] = Math.max(0, Math.min(255, ( 0.426*r + 0.430*g + 0.144*b) * 255));
        d[i+2] = Math.max(0, Math.min(255, ( 0.426*r + 1.430*g - 0.856*b) * 255));
        // d[i+3] alpha unchanged
    }
    ctx.putImageData(imageData, 0, 0);
}

// --- arg parsing ---
const args = argv.slice(2);
const themeArg = args.find((a) => a.startsWith("--theme="))?.split("=")[1];
const positional = args.filter((a) => !a.startsWith("--"));
const [inputFile, outputFile] = positional;

if (!inputFile || !outputFile) {
    console.error("Usage: node render.mjs [--theme=dark|light] <file.excalidraw> <output.png>");
    exit(1);
}

// --- load + export ---
const data = JSON.parse(readFileSync(inputFile, "utf8"));
const appState = { ...data.appState };
if (themeArg === "light") {
    appState.exportWithDarkMode = false;
}

// suppress frame borders/labels but keep them in the element list so they contribute
// to the canvas bounding box (frames often extend beyond their content elements)
appState.frameRendering = { enabled: false };
const canvas = await exportToCanvas({
    elements: data.elements,
    appState,
    files: data.files ?? {},
});

if (themeArg === "dark") {
    applyDarkModeFilter(canvas);
}

const dataUrl = canvas.toDataURL("image/png");
writeFileSync(outputFile, Buffer.from(dataUrl.split(",")[1], "base64"));
console.log(`Saved: ${outputFile}`);
