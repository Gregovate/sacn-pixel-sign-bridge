# sACN Pixel Sign Bridge

**Engineering Innovations · First public test build · 0.1.0**

Put a live message on a pixel-matrix sign from Home Assistant while the show's sequence keeps running. When the message expires, the bridge releases its sACN universes so a lower-priority show player can take over again.

This project grew out of the roadside seed-pixel signs at Making Spirits Bright. The public edition starts with one sign and a ten-second message. It includes the park's 80 × 34 split-panel wiring layout and supports horizontal progressive and serpentine matrices. Your Home Assistant automations choose the message and timing.

[![Add the Engineering Innovations app repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FGregovate%2Fsacn-pixel-sign-bridge)

1. On **Home Assistant OS (amd64)**, open the button above and select **Add**.
2. Under **Settings → Apps → Install app**, open **sACN Pixel Sign Bridge** and select **Install**.
3. Follow the [setup and first-message guide](sign_bridge/DOCS.md) to connect your broker and controller, identify the four corners, and display **WELCOME**.
4. Play an ordinary sequence through the controller. Verify the message takes over, then the sequence returns when the timer expires. This is the most important test to report.

**What you need:** an MQTT broker accessible to Home Assistant and the app, an E1.31 controller that accepts unicast sACN and honors universe priority, and dedicated sign universes. The public build accepts text and test commands over MQTT. Park-specific helpers, playlists and dashboards belong to the MSB installation.

**Testing a setup?** [Open an issue](https://github.com/Gregovate/sacn-pixel-sign-bridge/issues) with the controller model and firmware, show player, matrix dimensions, wiring layout, and what happened during handoff. Hardware compatibility for this public build is being established.

[Setup and troubleshooting](sign_bridge/DOCS.md) · [Version history](sign_bridge/CHANGELOG.md)
