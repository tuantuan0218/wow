<p align="center"><img src="assets/logo.svg" width="128" alt="OpenSkydive logo"></p>

# OpenSkydive

**An open-source, local-first, cross-platform alternative to voice-driven computer-use agents like OpenAI's Skydive.**

> 🚧 Work in progress. We're building in the open. Expect the first updates in a few days.

## What we're building

You tell your computer what you want, by voice or text, and an agent sees the screen and clicks, types and scrolls across apps to get it done. We want it to be:

- **Open source:** the agent, the platform adapters and the safety layer.
- **Local-first:** runs on open models such as Qwen3-VL on your own machine. Cloud models are optional.
- **Model-agnostic:** swap models at any time. A small, fast model handles quick tasks, and a larger one steps in when accuracy matters.
- **Cross-platform:** macOS first, then Windows and Linux.

## Planned architecture

- A **Rust core** for the agent loop, action schema, safety gate and fast/heavy model switching.
- **Platform adapters** for screen capture, the accessibility tree and input:
  - macOS: ScreenCaptureKit, AXUIElement, CGEvent
  - Windows: Windows.Graphics.Capture, UI Automation, SendInput
  - Linux: PipeWire / X11, AT-SPI
- **Model backends** that speak the OpenAI-compatible API: llama.cpp (`llama-server`), MLX and remote endpoints.

## Status

Early prototype. Star or watch the repo to follow along.

---

*OpenSkydive is an independent community project. It is not affiliated with, endorsed by or sponsored by OpenAI. "Skydive" is used only to describe the kind of product this is an alternative to.*

