# Demo video source

The landing-page demo is a [HyperFrames](https://hyperframes.heygen.com) composition (HTML + GSAP rendered to MP4). All "photos" are illustrated stand-ins; no real people appear.

```bash
npx hyperframes init demo --example blank --non-interactive
cp index.html demo/index.html && cd demo
npx hyperframes preview     # edit and scrub
npx hyperframes render      # MP4 -> landing/demo.mp4
```
