# sACN Pixel Sign Bridge

**Engineering Innovations · First public test build · 0.1.0**

Put a live message on a pixel-matrix sign from Home Assistant while the show's sequence keeps running. When the message expires, the bridge releases its sACN universes so a lower-priority show player can take over again.

This project grew out of the roadside seed-pixel signs at Making Spirits Bright. The public edition starts with one sign and a ten-second message. It includes the park's 80 × 34 active-pixel mapping and supports horizontal progressive and serpentine matrices. Your Home Assistant automations choose the message and timing.

## Uses

- **Tell guests where to tune.** Display “TUNE TO” on the first line and “89.1 FM” on the second so drivers can hear the show on their car radios. If you move to another FM frequency, update the sign message in Home Assistant while the sequence keeps playing.
- **Share show hours and voting information.** Show tonight’s opening and closing times, announce extended hours, or tell guests where to vote for their favorite song or display.
- **Show live traffic counts and conditions.** At Making Spirits Bright, Home Assistant supplies the number of cars that have entered and the current traffic status, so guests can see whether traffic is light, moderate, or busy.
- **Announce weather closures.** When weather closes the show, we display a closure notice so arriving drivers know the gates are closed.
- **Share food donation progress.** We display the total pounds of food collected so far this season and the percentage of our collection goal. Other displays can use their own Home Assistant sensors for messages like these. [Show a sensor value on your sign](sign_bridge/DOCS.md#5-display-a-home-assistant-sensor)
- **Choose text and background colors for each message.** Use green text on black for “OPEN” or white text on red for “CLOSED.” Set the foreground and background independently to suit your display.

## Installation

[![Add the Engineering Innovations app repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FGregovate%2Fsacn-pixel-sign-bridge)

1. On **Home Assistant OS (amd64)**, open the button above and select **Add**.
2. Under **Settings → Apps → Install app**, open **sACN Pixel Sign Bridge** and select **Install**.
3. Follow the [setup and first-message guide](sign_bridge/DOCS.md) to connect your broker and controller, identify the four corners, and display **WELCOME**.
4. Play an ordinary sequence through the controller. Verify the message takes over, then the sequence returns when the timer expires. This is the most important test to report.

**What you need:** an MQTT broker accessible to Home Assistant and the app, an E1.31 controller that accepts unicast sACN and honors universe priority, and dedicated sign universes. The public build accepts text and test commands over MQTT. Park-specific helpers, playlists and dashboards belong to the MSB installation.

**Falcon Player (FPP) — expected to work, untested.** Making Spirits Bright uses Light-O-Rama for show playback. FPP users can send E1.31 unicast to their pixel controller on the same sign universes as the bridge. Set FPP’s output priority below the bridge’s priority (for example, 100 and 150). The controller must honor both sources and resume the FPP sequence after the bridge releases the sign. MSB has not tested that handoff with FPP. [FPP channel outputs](https://manual.falconplayer.com/054-channel-outputs/) · [Ten-second handoff test](sign_bridge/DOCS.md#4-display-a-message-and-verify-handoff)

**Testing a setup?** [Open an issue](https://github.com/Gregovate/sacn-pixel-sign-bridge/issues) with the controller model and firmware, show player, matrix dimensions, wiring layout, and what happened during handoff. Hardware compatibility for this public build is being established.

## Hardware in the Making Spirits Bright signs

**Example bill of materials (BOM) for one MSB sign.** Your parts list depends on the matrix size, pixel type and voltage, and the controller and power equipment you already own. An assembled controller may include the power supply, enclosure and dangles. For a DIY build, count those parts individually and include a player computer only if your setup needs one.

| Part | What we used for one sign |
| --- | --- |
| Matrix backers | Two 6 mm black coroplast backers. Each has 40 × 36 mounting positions (1,440 per backer, 2,880 per sign). [Berry Production matrix backer](https://berry-production.com/product/matrix-1-40x36/) |
| Seed pixels | Visionary Light Shows 12 V XL seed pixels with 2-inch wire spacing. The vendor lists them as IP68 and supplies its spools with bare ends. [Visionary Light Shows seed pixels](https://visionarylightshows.com/collections/seed-pixels/products/12v-seed-pebble-fairy-pixels-ip68-rating-and-xconnect-free-shipping) |
| Controller | We reused two discontinued Light-O-Rama PixCon16 controllers, one per sign. Each drives 16 strings of 170 pixels. |
| Controller connections | We soldered LOR dangles onto the pixel strings for the PixCon16. If we change controllers, we can fit the strings with matching dangles, including xConnect for the HolidayCoro options below. |

We mounted the two backers side by side to make an 80 × 36 grid. We left the entire top and bottom rows empty (80 positions each) to fit the 16-output patch we could drive. That leaves **2,720 installed pixels per sign**, arranged as 80 columns × 34 populated rows. The **Front Entrance** Light-O-Rama preview (revision 65, prop `Open-Close Matrix 01`) defines an **80 × 34** grid with **2,720** numbered RGB pixels in **GRB** channel order. We checked every grid position against the bridge’s `msb_split_80x34` preset. Both 17-row halves start at their lower right as viewed from the front. Pixel 1 starts the bottom half and pixel 1,361 starts the top half.

The Front Entrance uses **universes 340–355**, with 170 RGB pixels (510 DMX channels) per universe. LOR records this continuous patch in three channel-grid entries. These are the addresses in the MSB show. Set the first universe to match your own controller.

| Preview pixel numbers | Start address | End address |
| --- | --- | --- |
| 1–1,000 | Universe 340, channel 1 | Universe 345, channel 450 |
| 1,001–2,000 | Universe 345, channel 451 | Universe 351, channel 390 |
| 2,001–2,720 | Universe 351, channel 391 | Universe 355, channel 510 |

**Choosing a controller.** The bridge sends unicast sACN (E1.31) over Ethernet. Match the controller’s input-universe patch to its physical outputs. One universe per output is the MSB configuration. Check that the receiving controller or gateway accepts two simultaneous sACN sources and honors universe priority. With a sequence playing, display a ten-second message and watch for the sequence to resume when the bridge releases the universes. [Controller setup and handoff test](sign_bridge/DOCS.md#4-display-a-message-and-verify-handoff)

### Controller options for a new sign

Each sign in the video connects directly to the show’s E1.31 Ethernet network through its own **Light-O-Rama PixCon16**. MSB also uses two 48-channel HolidayCoro AlphaPix controllers that plug directly into the show’s E1.31 Ethernet network. Every channel on those controllers is assigned to the Mega Cube or the Mega Tree. For a new sign with the same 16 strings, look for a dedicated 16-output pixel controller with native unicast E1.31 input.

| Option | What to order and check |
| --- | --- |
| HolidayCoro AlphaPix Classic 16 V3 Ready2Run (845), assembled | The controller receives E1.31 directly over Ethernet and has 16 local pixel outputs. The package includes the HC-2500 enclosure and 16 xConnect pigtails. Select the 12 V supply option for the sign. [HolidayCoro AlphaPix Classic 16 system](https://www.holidaycoro.com/16-Output-E1-31-Artnet-Pixel-Controller-Assembled-p/845.htm) |
| HolidayCoro Flex Ready2Run (952-1), assembled to order | Select the AlphaPix Evolution CPU, one local 16-port SPI board with 16 xConnect pigtails, and 12 V power sized for your strings and brightness. The system includes the HC-2500 enclosure. [HolidayCoro configurator](https://www.holidaycoro.com/Flex-System-Ready2Run-Assembled-Controller-p/952-1.htm) |
| Light-O-Rama Aurora Core, assembled 12 V | LOR supplies the board, enclosure and power supply. Dangles are an ordering option. [LOR assembled controller](https://store.lightorama.com/products/aurora-core-16-port-controller-assembled-12-volt-system) |
| Kulp K16, DIY | The **PocketBeagle 2** is the small computer that runs Falcon Player (FPP). The K16 plugs into it and provides the 16 pixel outputs. Select the computer and an FPP microSD card, then budget for the enclosure, 12 V supply, mounting, wiring, connectors and assembly. When FPP receives two network sources and drives the pixels locally, FPP 10.5 offers **Bridge Input Source Priority**. [K16 board and options](https://kulplights.com/product/k16/) · [FPP input settings](https://manual.falconplayer.com/020-fpp-settings/#inputoutput) |

HolidayCoro documents native E1.31 input. Two-source priority and release with the sign bridge still need confirmation for the specific AlphaPix model and firmware. Ask the vendor whether a priority-150 unicast source can temporarily override a continuously transmitting priority-100 source on the same universes, and how quickly the lower-priority source resumes after stream termination.

**Measuring sign power.** A plug-in wattmeter at the controller’s AC inlet measures the complete sign on that feed, including the power supply’s losses. Comparing a black frame with the brightest pattern you use measures the increase in wall watts. For pixel current alone, use a zeroed DC clamp meter on the single insulated positive lead feeding a pixel string. A reading from one string represents that string under the displayed pattern. Include any separate pixel power feeds when totaling the load. [Kill A Watt manual](https://www.p3international.com/manuals/p4400_manual.pdf) · [Fluke current-clamp guidance](https://www.fluke.com/en/learn/blog/clamps/using-accessory-current-clamps-with-fluke-dmms)

[Setup and troubleshooting](sign_bridge/DOCS.md) · [Version history](sign_bridge/CHANGELOG.md)
