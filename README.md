# Reolink Hub Playback Bridge (fork)

> **This is a fork.** It's based on
> [mfncl9991/reolink-hub-playback-bridge](https://github.com/mfncl9991/reolink-hub-playback-bridge)
> by Mark Fulton (MIT licence). The fast playback path, the integration and most
> of the card come from that project, and its commit history is kept here. This
> fork adds the changes listed below. For the original project, its own issues and
> its own releases, use the link above.

A custom Home Assistant integration and Lovelace card for Reolink **Home Hub / NVR**
owners whose recorded-clip playback is unusably slow. It swaps the CGI command Home
Assistant uses to fetch clips for the one Reolink's own app already uses, and ships a
player that decodes what comes back.

| Recordings | Live view |
|---|---|
| ![Recordings with thumbnails on every clip and the newest clip ready to play](docs/images/recordings.png) | ![Live view with the push-to-talk button](docs/images/live-view.png) |

## What this fork changes

- **No autoplay.** The newest clip is selected and shown with a play button, but
  nothing streams until you tap play or a clip. A finished clip doesn't replay by
  itself, and a card that comes back on screen doesn't resume by itself either.
- **Thumbnails on clips.** Every clip in the strip under the player shows a still
  image from the recording. Reolink has no thumbnail API for recordings, so the
  integration grabs one frame per clip with Home Assistant's built-in ffmpeg. See
  [Thumbnails](#thumbnails).
- **Push-to-talk in live view.** A hold-to-talk button sends your microphone to the
  camera for two-way audio. See [Push-to-talk](#push-to-talk) for what it needs.
- **Choose how the card opens:** `start_view: recordings` (default) or
  `start_view: live`.
- **Layout fix.** Live and Recordings are now a switch at the top of the card,
  with day navigation (or PTZ and push-to-talk) in a second row. The old single
  row didn't wrap, so on narrow cards the LIVE button ended up outside the card.
- **HACS installs the card too.** The card now ships inside the integration and is
  served by it. HACS only installs `custom_components/` for integrations, so the
  old `www/` folder was never installed by HACS. Only one dashboard resource is
  needed now; the card loads `mpegts.js` itself.

## Why?

Home Assistant's built-in `reolink` integration resolves recorded clips on hub/NVR-class
devices (`is_hub` / `is_nvr`) via the `Download`/`NvrDownload` CGI command. On a Reolink
Home Hub that command is throttled to roughly 200-250KB/s regardless of the clip's actual
resolution or bitrate, and it ignores HTTP Range requests entirely, so there's no seeking
either. A 30-second clip can take half a minute just to buffer.

The Home Hub's own web client doesn't use `Download`/`NvrDownload` for this. It uses
`Playback`, which isn't throttled. Switching to it uncovers a second problem: the Home
Hub serves the response as raw FLV no matter what the filename says, and no browser can
decode FLV through a plain `<video>` tag. This project resolves clips via `Playback`
instead, demuxes the FLV client-side with [mpegts.js](https://github.com/xqq/mpegts.js)
into fragmented MP4 fed through Media Source Extensions, and wraps the result in a
Lovelace card.

The full root-cause writeup is in
[starkillerOG/reolink_aio#184](https://github.com/starkillerOG/reolink_aio/issues/184).

## Features

- Recorded-clip playback via the Home Hub's unthrottled `Playback` CGI command instead
  of the throttled `Download`/`NvrDownload` path
- Day stepper with a calendar popup, and a scrollable strip of clips with thumbnails
- AI-trigger filter chips (person, vehicle, animal, and others Reolink detects)
- Live view through the same FLV/mpegts.js pipeline, with a quality toggle between the
  full-resolution main stream and the always-playable sub stream
- Push-to-talk in live view, for cameras with two-way audio
- Optional PTZ controls (pan/tilt/zoom, presets) for cameras that support them
- Optional manual-record button, wired to whatever switch entity you set up
- A `switch.reolink_hub_playback_bridge_force_live_view` entity, so an automation can
  jump a card straight into live view (e.g. on a security alert)

## Requirements

- A Reolink **Home Hub or NVR** with cameras registered through it. Standalone
  (non-hub) Reolink cameras aren't routed through the throttled code path in the
  built-in integration, so this project has nothing to fix for them.
- Home Assistant 2025.1 or newer, with the built-in `reolink` integration already
  configured. This reuses that integration's connection rather than storing its own
  credentials.
- A browser with MediaSource Extensions support (all current major browsers qualify).

## A note on scope

The original project was built with heavy AI assistance and tested against one setup:
a single Reolink Home Hub with four cameras. The changes in this fork were also made
with AI assistance. Thumbnails and push-to-talk depend on your hub and cameras, and
haven't been tested on many models. Treat them as best effort.

## Installation

### HACS (custom repository)

1. If you have the original Reolink Hub Playback Bridge installed, remove it first.
   This fork uses the same integration domain and card type, so your existing cards
   keep working.
2. In HACS, open the three-dot menu → **Custom repositories**.
3. Add `https://github.com/sonkarlsen/reolink-hub-playback-bridge` with category
   **Integration**.
4. Search for "Reolink Hub Playback Bridge (fork)" and install.
5. Restart Home Assistant.
6. Go to **Settings → Devices & Services → Add Integration**, search for "Reolink
   Hub Playback Bridge," and press Submit. There's nothing to fill in.
7. If your dashboards use the default **storage** mode, the card is registered as a
   dashboard resource for you (and old `/local/reolink-hub-playback-bridge/`
   resources are removed). Hard-refresh your browser (Cmd/Ctrl+Shift+R) afterwards.
   If your dashboards are in **YAML mode**, add this resource by hand as a
   **JavaScript module**:

   ```
   /reolink_hub_playback_bridge/frontend/reolink-hub-playback-bridge-card.js
   ```

### Manual

1. Copy `custom_components/reolink_hub_playback_bridge/` into your Home Assistant
   config's `custom_components/` directory.
2. Restart Home Assistant, then follow step 6 above.

## Configuration

Enable the integration via **Settings → Devices & Services → Add Integration →
Reolink Hub Playback Bridge**, then press Submit. Everything else lives on the card's
own config.

Open the card's visual editor and pick the camera device; a WebSocket call fills in
the rest (media source IDs, PTZ entities, and so on).

| Field | Required | Description |
|---|---|---|
| `media_source_id` | Yes | A `media-source://reolink_hub_playback_bridge/RES\|...` identifier, normally auto-filled by the device picker. |
| `start_view` | No | `recordings` (default) shows the newest clip ready to play. `live` opens the live view when the card comes on screen. |
| `thumbnails` | No | Set to `false` to show clips without thumbnails. Defaults to on. |
| `ptt` | No | Set to `true` to show the hold-to-talk button in live view. |
| `talk_camera_entity` | No | Camera entity used for push-to-talk. Defaults to `live_camera_entity`. |
| `live_camera_entity` | No | Camera entity to show in live view. |
| `record_switch_entity` | No | A `switch` entity for a manual-record button, shown only while live view is active. |
| `record_auto_stop_minutes` | No | How long a manual recording runs before stopping itself - 1/5/10/15/30/60 minutes, or Off. Defaults to 5 minutes. |
| `battery_entity` | No | A `sensor` entity for a battery badge. |
| `battery_dashboard_path` | No | A path in your Home Assistant frontend to open when the battery badge is tapped. |
| `ptz_pad_entity_prefix` | No | Prefix for per-direction `button` entities (e.g. `button.patio_ptz` for `button.patio_ptz_up`, `_down`, and so on). Enables the PTZ pad. |
| `ptz_preset_entity` | No | A `select` entity whose `options` populate the preset list. |
| `ptz_guard_entity` | No | A `button` entity for a "return to default position" action. |
| `ptz_zoom_entity` | No | A `number` entity for a zoom rocker, on cameras with motorized zoom. |
| `hq_available` | No | Whether the high-resolution stream is offered at all. Defaults to off. |
| `hq_default` | No | Whether high resolution is the opening quality when `hq_available` is set. |
| `calendar_trigger_highlighting` | No | Set to `false` to skip fetching per-day AI-trigger summaries for the calendar popup. |
| `cross_origin_host` | No | Routes stream requests through a second origin pointed at the same backend. Only needed for a Home Assistant frontend Service Worker bug that corrupts large chunked-transfer fetches; most setups won't need this. |
| `live_trigger_entity` | No | Any entity whose state going `on` forces this card into live view - typically `switch.reolink_hub_playback_bridge_force_live_view`. Edge-triggered, and only while the card is on screen. |

Example:

```yaml
type: custom:reolink-hub-playback-bridge-card
media_source_id: media-source://reolink_hub_playback_bridge/RES|<entry_id>|0|sub
live_camera_entity: camera.front_door_fluent
start_view: recordings
ptt: true
```

## Thumbnails

Reolink hubs and NVRs have no API for recording thumbnails. The integration makes
them itself: for each clip it opens the clip's `Playback` stream, takes one frame a
couple of seconds in with Home Assistant's built-in ffmpeg, and keeps it in memory
(up to 400 thumbnails, cleared on restart).

The hub only has a few concurrent `Playback` slots, so thumbnails are made one at a
time, only for clips scrolled into view, and never while a clip or the live view is
playing - the video always comes first. The first time a day is opened, thumbnails
appear one by one; after that they're instant. Set `thumbnails: false` to turn them
off.

## Push-to-talk

Hold the **Hold to talk** button in live view to speak through the camera; release it
to stop. The microphone audio goes through Home Assistant's own WebRTC camera API
(the go2rtc that ships with Home Assistant), which passes it to the camera as RTSP
back-channel audio.

It needs:

- **A camera with two-way audio over RTSP.** Support varies by Reolink model and
  firmware. Doorbells are the most likely to work; battery cameras behind a Home Hub
  often don't offer it at all.
- **WebRTC for that camera in Home Assistant.** If the camera's own live view in Home
  Assistant plays over WebRTC, this is in place.
- **HTTPS.** Browsers only allow the microphone on secure pages (or `localhost`).
  Over plain `http://` the button shows a message instead.

If talking doesn't reach the camera, the card shows the error Home Assistant
reports. If the camera's talk audio comes from a different camera entity (for example
a separate go2rtc stream), set `talk_camera_entity`.

## Force Live View switch

The integration creates one `switch.reolink_hub_playback_bridge_force_live_view`
entity automatically. Turn it on from an automation when you want to interrupt
whatever's on screen with a live feed (e.g. a security alert), turn it back off after,
and set `live_trigger_entity` to it on the cards that should react. Only the card
actually visible when it turns on responds.

## PTZ pad PIR suppression and manual-record auto-stop

Two card features are entirely backend-managed:

- **PTZ pad: suppress PIR while panning.** Opening the Move pad floors that camera's
  PIR sensitivity while the pad is open and restores it on close, so panning doesn't
  set off motion alerts. The backend also schedules its own restore after 5 minutes,
  so a closed tab can't leave PIR floored. Needs `number.<slug>_pir_sensitivity`
  (created by the built-in `reolink` integration).
- **Manual-record button auto-stop.** Starting a recording schedules the backend to
  turn the switch off again after `record_auto_stop_minutes`, even if you close the
  dashboard.

If you run your own "snooze this camera" automation with a
`timer.<slug>_camera_snooze` entity, PIR suppression reads its state so the two don't
fight over the same camera. This integration never creates that timer.

## Not seeing the new features?

Open the card's visual editor: the bottom line should read **Card version 1.4.1 (fork)** (or newer). If it doesn't, an older copy of the card is still loaded:

1. Check that HACS lists **Reolink Hub Playback Bridge (fork)** from `sonkarlsen/reolink-hub-playback-bridge`, not the original repository.
2. Restart Home Assistant after installing or updating, so the integration can replace the old card file and resources.
3. Under **Settings → Dashboards → ⋮ → Resources**, remove any entry under `/local/reolink-hub-playback-bridge/`.
4. Hard-refresh the browser (Cmd/Ctrl+Shift+R). In the companion app: **Settings → Companion app → Debugging → Reset frontend cache**.

## Known limitations

- High-resolution ("Clear"/4K/HEVC) playback can be inconsistent; it stutters on some
  clips.
- The PTZ preset select entity isn't named consistently across camera models. The
  backend matches by substring, but an unusual naming scheme could slip through.
- Seeking beyond what's already buffered may not work mid-clip, since the Home Hub
  doesn't support HTTP Range requests.
- Thumbnails take a moment each the first time, and some hubs may refuse the extra
  `Playback` connection; the clip then shows its time without an image.

## License

MIT, see [LICENSE](LICENSE). The original code is © Mark Fulton; changes in this fork
are © Reolink Hub Playback Bridge fork contributors. The vendored `mpegts.js` is
Apache License 2.0, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
