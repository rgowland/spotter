# Spotter User Manual

Spotter turns a video of a bouldering attempt into movement tips and a training plan aimed at what held you back.

> **Prototype — please read.** This is an early prototype. It runs on a single computer and doesn't yet protect your data the way the finished app will (no encryption, no secure connection). Only use it on a trusted machine, and only with videos of climbers who have agreed to take part.

This manual grows with the app: each development stage adds the features it delivered and a set of **Try it** scenarios you can follow to see them working. See the [implementation plan](../sys_eng/implementation_plan.md) for the stages.

## What you can do now

*Stage 0 (foundations).* Spotter starts up and shows its home page. There are no climbing features yet: accounts arrive in stage 1, walls and problems in stage 2, and video analysis after that.

## Getting started

Spotter runs on your own computer and you use it in a web browser. Someone on the development team will normally set it up for you; the full installation steps are in the [README](../README.md#installation).

1. In the Spotter folder, start the server:

   ```bash
   uv run python -m app
   ```

   You'll see a line like `Uvicorn running on http://127.0.0.1:8006`. The number at the end is the port, set in the `.env` file.
2. Open that address (e.g. `http://127.0.0.1:8006`) in your browser.
3. To stop Spotter, press **Ctrl+C** in the window where you started it.

Spotter only accepts connections from the same computer, on purpose: the prototype isn't secure enough to be reachable from other machines.

## Features

### Home page

The home page is where you'll start a new analysis and see your current training plan. For now it shows a welcome message and what's available so far. The orange banner at the top is a reminder that this is a prototype.

### Health check

`/health` (e.g. `http://127.0.0.1:8006/health`) shows whether Spotter and its database are working. It's mainly for troubleshooting: if something seems wrong, open it and check both say `ok`.

## Try it

Scenarios to check the features built so far. Each stage adds its own.

### Stage 0 — Foundations

1. **Start Spotter and open the home page.** Start the server (see [Getting started](#getting-started)) and open the address in your browser. You should see the heading **Ready to climb?** and the prototype banner.
2. **Check the app is healthy.** Open `/health`. You should see `{"status":"ok","database":"ok"}`.

## Known limitations

- Prototype only: run on a trusted machine, with consenting test climbers.
- No accounts, walls or video analysis yet.
- Videos will be uploaded from your computer through the browser; there is no phone app yet.
