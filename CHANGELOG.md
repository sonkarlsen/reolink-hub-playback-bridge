# Changelog

Changes in this fork. For the history before the fork, see the commit log and
[mfncl9991/reolink-hub-playback-bridge](https://github.com/mfncl9991/reolink-hub-playback-bridge).

## 1.4.1 (fork)

- Fixes the new card not being used when an older copy of the card was still loaded from `www/reolink-hub-playback-bridge/`: that file is now replaced with a forwarder to the integration's card (the old file is kept as `.bak`).
- Thumbnails can no longer stop the integration from loading if ffmpeg isn't available.
- The card shows its version in the editor and in the browser console, and warns in the console if an older copy was loaded first.

## 1.4.0 (fork)

- No autoplay: the newest clip is shown ready to play, and nothing streams until you tap it. Finished clips don't replay by themselves.
- Thumbnails on every clip, made with Home Assistant's ffmpeg one at a time and cached in memory. Turn off with `thumbnails: false`.
- Push-to-talk button in live view through Home Assistant's WebRTC camera API (`ptt: true`, optional `talk_camera_entity`).
- `start_view` option: open the card with recordings (default) or live view.
- Layout: a Recordings/Live switch at the top and a second row for day navigation, PTZ and push-to-talk. The LIVE button no longer ends up outside narrow cards.
- The card ships inside the integration and is served by it, so HACS installs it. Only one dashboard resource is needed; the card loads mpegts.js itself. Old `/local/reolink-hub-playback-bridge/` resources are removed automatically.