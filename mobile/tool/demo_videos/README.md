# Primora How-To Videos

Records the how-to clips twice: on the phone app (Android emulator, with tap dots) and on the website (desktop browser, with a mouse pointer). Both have a caption band and a spoken narration. The finished MP4s go to `%USERPROFILE%\Videos\Primora demos\` (set `DEMO_OUT` to change).

**Phone** (`clips.py`): 1080×2520 portrait, files `01-…` to `12-…` below.
**Desktop** (`web_clips.py`): 1920×1080, the same twelve topics on the website, files `web-01-sign-up.mp4` … `web-12-report-an-issue.mp4`. It drives the installed Microsoft Edge headless through Playwright (`pip install playwright`, no browser download) and doesn't need the emulator. Run it the same way: `python web_clips.py` (all, in order) or `python web_clips.py invoices cash`.

| File | Clip |
|---|---|
| `01-sign-up.mp4` | Sign up on the website (in Chrome on the phone), confirm the email, sign in to the app |
| `02-add-an-estate.mp4` | Add an estate (property) |
| `03-add-units.mp4` | Add units to the estate |
| `04-add-a-tenant.mp4` | Add a tenant |
| `05-add-a-lease.mp4` | Start a lease |
| `06-pay-for-your-plan.mp4` | Pay for the Primora plan by mobile money |
| `07-how-invoices-are-raised.mp4` | First invoices, automatic rent invoices, a one-off bill |
| `08-record-a-cash-payment.mp4` | Record a cash payment and see the receipt |
| `09-tenant-sign-in.mp4` | Tenant signs in with an SMS code |
| `10-tenant-views-invoices.mp4` | Tenant views their bills |
| `11-tenant-pays.mp4` | Tenant pays by mobile money |
| `12-report-an-issue.mp4` | Tenant reports an issue, the landlord replies, the tenant sees it |

## Before Recording

1. **Emulator:** start the `Primora_Pixel` AVD (Android 16).
2. **App:** install the debug build pointed at the local server:
   `flutter build apk --debug --target-platform android-x64 --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1`, then `adb install -r build/app/outputs/flutter-apk/app-debug.apk`.
3. **Fake SMS provider:** `python fake_sms.py` (keep it running). It answers like the SMS provider but sends nothing; every message is saved to `.sms.jsonl` in the videos folder, where the script reads tenant sign-in codes.
4. **Server:** start the local server with SMS pointed at the fake provider, mail to the log and the fake payment gateway, so no SMS, email or mobile money request leaves the machine:
   `MARZ_SMS_ENABLED=true MARZ_SMS_BASE_URL=http://127.0.0.1:9911 MARZ_SMS_API_KEY=demo MARZ_SMS_API_SECRET=demo PAYMENTS_GATEWAY=fake MAIL_MAILER=log php artisan serve --host=0.0.0.0 --port=8000 --no-reload`
   (With SMS simply off, the tenant code screen shows a "Development: SMS is off…" note, which shouldn't be in the videos.)
5. **Tools:** Python 3 with `pip install websocket-client edge-tts`, and `ffmpeg` / `ffprobe` on the PATH. The emulator needs internet for the narration voice.

## Recording

```
cd mobile/tool/demo_videos
python clips.py                    # all twelve, in order (clip 1 resets the demo account)
python clips.py invoices cash      # only some
python clips.py --cleanup          # delete the demo landlord from the local database
```

The clips build on each other (clip 1 creates the demo landlord Sarah Nakato / Acacia Homes Ltd, clip 5 needs the tenant from clip 4, and so on), so run them in order after any reset. Never point this at staging or production: it signs up and deletes a demo landlord.

## Options

| Setting | Default | Notes |
|---|---|---|
| `DEMO_VOICE` | `en-KE-AsiliaNeural` | Female East African English (there is no Ugandan voice). `python -m edge_tts --list-voices` lists others, e.g. `en-TZ-ImaniNeural`, `en-US-AndrewNeural`. |
| `DEMO_RATE` | `-5%` | Speaking speed. |
| `DEMO_NARRATE` | `1` | `0` records silent clips (captions only). |
| `DEMO_OUT` | `~/Videos/Primora demos` | Where the MP4s go. |
| `DEMO_KEEP_RAW` | `0` | `1` keeps the untrimmed recording beside each clip. |

The narration text is sent to Microsoft's speech service (edge-tts); it contains only the tutorial sentences.

## How It Works

- `demo.py` drives the device with `adb`: it finds buttons and fields through the accessibility tree (`uiautomator dump`), taps them for real (so Android's tap dots show), and types a few characters at a time. Web pages in Chrome are measured through Chrome DevTools instead, because Chrome hides the page from the accessibility tree while a field has focus.
- `screenrecord` films each clip. Time the script spends reading the screen is trimmed out, except while a line is being spoken, so the narration always matches what is on screen. A clip that switches who is signed in (clip 12) is filmed in parts and joined.
- ffmpeg adds the navy caption band, burns in the captions and mixes in the narration.
- `clips.py` holds the twelve clips: each caption is a `c.say('caption', 'spoken version')` line.
