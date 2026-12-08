# sACN Pixel Sign Bridge

**Engineering Innovations · First public test build · 0.1.0**

Put a live message on a pixel-matrix sign from Home Assistant while the show's sequence keeps running. When the message expires, the bridge releases its sACN universes so a lower-priority show player can take over again.

This project grew out of the roadside seed-pixel signs at Making Spirits Bright. The public edition starts with one sign and a ten-second message. It includes the park's 80 × 34 active-pixel mapping and supports horizontal progressive and serpentine matrices. Your Home Assistant automations choose the message and timing.

[![Add the Engineering Innovations app repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FGregovate%2Fsacn-pixel-sign-bridge)

1. On **Home Assistant OS (amd64)**, open the button above and select **Add**.
2. Under **Settings → Apps → Install app**, open **sACN Pixel Sign Bridge** and select **Install**.
3. Follow the [setup and first-message guide](sign_bridge/DOCS.md) to connect your broker and controller, identify the four corners, and display **WELCOME**.
4. Play an ordinary sequence through the controller. Verify the message takes over, then the sequence returns when the timer expires. This is the most important test to report.

**What you need:** an MQTT broker accessible to Home Assistant and the app, an E1.31 controller that accepts unicast sACN and honors universe priority, and dedicated sign universes. The public build accepts text and test commands over MQTT. Park-specific helpers, playlists and dashboards belong to the MSB installation.

**Testing a setup?** [Open an issue](https://github.com/Gregovate/sacn-pixel-sign-bridge/issues) with the controller model and firmware, show player, matrix dimensions, wiring layout, and what happened during handoff. Hardware compatibility for this public build is being established.

## Hardware in the Making Spirits Bright signs

| Part | What we used for one sign |
| --- | --- |
| Matrix backers | Two 6 mm black coroplast backers. Each has 40 × 36 mounting positions (1,440 per backer, 2,880 per sign). [Berry Production matrix backer](https://berry-production.com/product/matrix-1-40x36/) |
| Seed pixels | Visionary Light Shows 12 V XL seed pixels with 2-inch wire spacing. The vendor lists them as IP68 and supplies its spools with bare ends. [Visionary Light Shows seed pixels](https://visionarylightshows.com/collections/seed-pixels/products/12v-seed-pebble-fairy-pixels-ip68-rating-and-xconnect-free-shipping) |
| Controller | We reused two discontinued Light-O-Rama PixCon16 controllers, one per sign. Each drives 16 strings of 170 pixels. |
| Controller connections | We soldered on LOR connector pigtails (“dangles”) for the 16 pixel outputs. |

We mounted the two backers side by side to make an 80 × 36 grid. We left the entire top and bottom rows empty (80 positions each) to fit the 16-output patch we could drive. That leaves **2,720 installed pixels per sign**, arranged as 80 columns × 34 populated rows. The **Front Entrance** Light-O-Rama preview (revision 65, prop `Open-Close Matrix 01`) defines an **80 × 34** grid with **2,720** numbered RGB pixels in **GRB** channel order. We checked every grid position against the bridge’s `msb_split_80x34` preset. Both 17-row halves start at their lower right as viewed from the front. Pixel 1 starts the bottom half and pixel 1,361 starts the top half.

The Front Entrance uses **universes 340–355**, with 170 RGB pixels (510 DMX channels) per universe. LOR records this continuous patch in three channel-grid entries. These are the addresses in the MSB show. Set the first universe to match your own controller.

| Preview pixel numbers | Start address | End address |
| --- | --- | --- |
| 1–1,000 | Universe 340, channel 1 | Universe 345, channel 450 |
| 1,001–2,000 | Universe 345, channel 451 | Universe 351, channel 390 |
| 2,001–2,720 | Universe 351, channel 391 | Universe 355, channel 510 |

**Choosing a controller.** The bridge sends unicast sACN (E1.31) over Ethernet. The LOR pigtails connect the controller outputs to the pixel strings. Match the controller’s input-universe patch to its physical outputs. One universe per output is the MSB configuration. Check that the receiving controller or gateway accepts two simultaneous sACN sources and honors universe priority. With a sequence playing, display a ten-second message and watch for the sequence to resume when the bridge releases the universes. [Controller setup and handoff test](sign_bridge/DOCS.md#4-display-a-message-and-verify-handoff)

**Lower-cost option for a new build.** The Kulp Lights K16 has 16 local pixel outputs, supports 12 V and has wired Ethernet. Select a PocketBeagle 2 and an SD card with Falcon Player (FPP). The board drives WS281x-compatible pixels, so check the pixel protocol when choosing strands. FPP 10.5 includes **Bridge Input Source Priority** under the advanced Input/Output settings. Enable it so the sign bridge can take priority over the running show. The K16 is a candidate for bench testing. The MSB signs in the video run on the PixCon16. [K16 board and options](https://kulplights.com/product/k16/) · [FPP input settings](https://manual.falconplayer.com/020-fpp-settings/#inputoutput)

[Setup and troubleshooting](sign_bridge/DOCS.md) · [Version history](sign_bridge/CHANGELOG.md)
