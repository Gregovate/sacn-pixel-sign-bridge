# Set up your first sign

## 1. Gather the settings

Use the **controller's sACN input configuration** to find its IPv4 address, first universe, and channels per universe. The bridge sends three channels per pixel, starting at channel 1 of each universe, across consecutive universes. A common configuration is 170 RGB pixels (510 channels) per universe. Configure the controller to match. Each addressed universe must be dedicated to the sign because universe priority applies to the whole universe.

The beta supports one horizontal-row matrix on one unicast controller and up to 64 universes. Count width and height as seen by someone reading the sign. For a matrix of 80 × 34 at 170 pixels per universe, reserve 16 consecutive universes.

On Home Assistant OS, configure the **MQTT integration** with your broker and confirm the integration is connected. The app also connects to that broker. For the Mosquitto broker app on Home Assistant OS, use host `core-mosquitto`. With a separate broker, use its reachable hostname or IP. This build uses MQTT over TCP on your local network.

## 2. Install and configure the app

1. Use the **Add repository** button in the project README. You can also open **Settings → Apps → Install app → ⋮ → Repositories** and add `https://github.com/Gregovate/sacn-pixel-sign-bridge`.
2. Open **sACN Pixel Sign Bridge**, select **Install**, and wait for the local image build.
3. Open **Configuration**. Enable **Show unused optional configuration options** if the controller or MQTT credential fields are hidden. Enter the settings below. In YAML mode, add the optional keys to the existing options.
4. Select **Save**, then **Start** on the **Info** tab. On **Log**, look for `Listening on pixel_sign/command` (or your chosen topic). Starting the bridge leaves the controller available to the show. Restart the app after editing options.

| App setting | What to enter |
| --- | --- |
| `sign_name` | A short name for this sACN source, such as `Driveway Sign`. |
| `controller_ip` | The IPv4 address of your **pixel controller**. Required before starting. |
| `bind_ip` | Leave `0.0.0.0` for automatic routing. With multiple networks, enter the **Home Assistant host's** address on the lighting network. |
| `first_universe`, `pixels_per_universe` | Match the controller's input patch. Universe numbering starts at 1. Each universe begins with a whole pixel. |
| `width`, `height` | Visible dimensions in pixels. |
| `layout`, `start_corner` | Choose `progressive` for rows wired in the same direction or `serpentine` for alternating rows. Select the corner containing the first pixel as viewed from the front. |
| `color_order` | Channel order expected at the controller input. Start with RGB if the controller already corrects the physical pixel order. |
| `priority` | Use a value higher than your normal show source. The default of 150 works with a show source at 100 when the controller honors per-universe priority. |
| `mqtt_host`, `mqtt_port` | Address of your broker and its plain MQTT port (usually 1883). |
| `mqtt_username`, `mqtt_password` | Enter a broker account with subscribe access to the command topic. |
| `mqtt_topic` | Default `pixel_sign/command`. Use the same topic in every example below if you change it. |

**Making Spirits Bright preset.** Set layout to `msb_split_80x34`, width to 80, height to 34, pixels per universe to 170, and color order to GRB to reproduce the park's channel mapping. The preset fixes the starting corner for each half internally. Enter your own controller address and first universe.

## 3. Check the wiring

In Home Assistant, go to **Developer tools → Actions**, switch to YAML mode, paste the following, and select **Perform action**. For the first test, use a sign or universes available for testing.

```yaml
action: mqtt.publish
data:
  topic: pixel_sign/command
  payload: '{"command":"test","seconds":10}'
  qos: 0
  retain: false
```

Facing the sign, you should see **red at top left, green at top right, blue at bottom left, and white at bottom right**. The center stays dark where the matrix is large enough. After ten seconds the overlay ends.

## 4. Display a message and verify handoff

Start your normal show player on the same universes with a moving pattern you can recognize. Then run this second action. You should see **WELCOME**, followed by the still-running pattern when the ten seconds expire.

```yaml
action: mqtt.publish
data:
  topic: pixel_sign/command
  payload: '{"command":"show","lines":["WELCOME"],"color":"#00FF00","seconds":10}'
  qos: 0
  retain: false
```

To release immediately, send `{"command":"release"}` as the payload on the same topic. The bridge also releases when it detects an MQTT disconnect or stops normally. The controller decides what appears after release. Leave the show player transmitting while you test handoff.

## 5. Display a Home Assistant sensor

Replace `sensor.outdoor_temperature` with your sensor's entity ID. This example shows its value and unit on the second line. Add the action to an automation to display an update when you choose.

```yaml
action: mqtt.publish
data:
  topic: pixel_sign/command
  qos: 0
  retain: false
  payload: >-
    {% set entity = 'sensor.outdoor_temperature' %}
    {% if has_value(entity) %}
      {{ {'command': 'show', 'lines': ['OUTSIDE', states(entity) ~ ' ' ~
          (state_attr(entity, 'unit_of_measurement') or '')], 'seconds': 10} | to_json }}
    {% else %}
      {{ {'command': 'release'} | to_json }}
    {% endif %}
```

Messages accept one or two lines, optional `color` and `background` as `#RRGGBB`, and an integer duration of 1–300 seconds (default 10). A fresh message replaces the current overlay and starts a fresh timer. For a rotation, send the next timed message from an HA automation. Publish with retain off. The app ignores retained commands replayed when it subscribes.

## Troubleshooting

| Observation | Check |
| --- | --- |
| Repository added but app is missing | This release lists amd64 only. Refresh the app store on a supported Home Assistant OS installation. |
| App stops during startup | Read the app log. Enter the controller IP and check the dimensions, universe range and bind address. |
| App doesn't log “Listening” | Check the broker address, port, credentials and its subscription permissions. |
| Log shows “Displaying” but the sign stays on the show | Check controller unicast routing, UDP port 5568, universe numbers, and whether the controller honors both senders' priorities. A successful send log cannot confirm receipt. |
| Colors are swapped | Check the controller input order using the four corners. Apply the color conversion once. |
| Rows are reversed or split in the wrong place | Check the first physical pixel, row direction, pixels per universe, and whether the controller is also applying a zigzag. |
| Sign stays on its last frame after release | Confirm the lower-priority source is still transmitting on every sign universe. Check the controller's priority, merge and hold-last-frame settings. Run the explicit release test and report the controller model and firmware. |
