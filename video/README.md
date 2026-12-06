# Demo video source

The landing-page demo is a [HyperFrames](https://hyperframes.heygen.com) composition (HTML + GSAP rendered to MP4). All "photos" are illustrated stand-ins; no real people appear.

```bash
npx hyperframes init demo --example blank --non-interactive
cp index.html demo/index.html && cd demo
npx hyperframes preview     # edit and scrub
npx hyperframes render      # MP4 -> landing/demo.mp4
```

## Audio

The voiceover is [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (`af_heart`, Apache-2.0 model) run locally through `npx hyperframes tts`. The music is original: `python make_music.py out.wav` synthesises it with numpy, ducked under the narration windows.
