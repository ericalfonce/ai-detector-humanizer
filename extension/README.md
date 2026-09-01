# Chrome Extension (Manifest V3)

A small popup that calls your local API (`http://localhost:8000`) to Detect or
Humanize text. You can paste text or grab the current-tab's text selection.

## Load unpacked

1. Make sure the FastAPI server is running on `localhost:8000` (see root `README.md`).
2. Open Chrome and go to `chrome://extensions`.
3. Enable **Developer mode** (toggle in the top-right).
4. Click **Load unpacked** and select this `extension/` folder.
5. Pin the extension and click its icon.

## Grab selection

The popup uses the `scripting` permission (with `activeTab`) to read the
current tab's text selection into the textarea.

## Note

- `host_permissions` is scoped to `http://localhost:8000/*` only.
- The popup does not make any external/cloud calls; everything goes to your
  local API.
